"""Unit tests. Fixtures are synthetic and labelled as such; the live demo
runs on real Taoswap data (see data/snapshot-2026-12-23.json)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import watchtower as w


def neuron(**kw):
    base = {"uid": 0, "stake": 0.0, "vtrust": 0.0, "consensus": 0.0,
            "dividends": 0.0, "incentive": 0.0, "emission": 0.0,
            "hotkey": "5Test", "type": "miner", "status": "ACTIVE",
            "is_validator": False, "last_update": 100}
    return {**base, **kw}


def snap(neurons, netuid=99):
    return {"fetched_at": "2026-12-23T00:00:00Z", "source": "test-fixture",
            "subnet": {"id": netuid, "name": "Fixture"}, "count": len(neurons),
            "neurons": neurons}


class Rules(unittest.TestCase):
    def test_stale_validator_earning_is_critical(self):
        s = snap([neuron(uid=1, is_validator=True, stake=1000, emission=5,
                         vtrust=0.99, last_update=200_000)])
        alerts = w.scan_snapshot(s)
        stale = [a for a in alerts if a["rule"] == "stale_validator"]
        self.assertEqual(len(stale), 1)
        self.assertEqual(stale[0]["severity"], "critical")

    def test_healthy_validator_no_alert(self):
        neurons = [neuron(uid=i, is_validator=True, stake=100, emission=1,
                          vtrust=0.999, last_update=120) for i in range(5)]
        neurons += [neuron(uid=10 + i, incentive=0.1, emission=1) for i in range(5)]
        self.assertEqual(w.scan_snapshot(snap(neurons)), [])

    def test_low_vtrust_and_dominance(self):
        s = snap([neuron(uid=1, is_validator=True, stake=10, vtrust=0.4, last_update=10),
                  neuron(uid=2, incentive=0.95, consensus=0.95, emission=1)])
        rules = {a["rule"] for a in w.scan_snapshot(s)}
        self.assertIn("low_vtrust_validator", rules)
        self.assertIn("incentive_dominance", rules)


class Receipts(unittest.TestCase):
    def test_hash_chain_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            alerts = w.scan_snapshot(snap(
                [neuron(uid=1, is_validator=True, stake=1, emission=1,
                        vtrust=0.99, last_update=99_999)]))
            new = w.append_receipts(path, alerts, "2026-12-23T00:00:00Z")
            self.assertTrue(new)
            # dedupe: same alert again while pending -> no new receipt
            self.assertEqual(w.append_receipts(path, alerts, "2026-12-23T01:00:00Z"), [])
            ok, _ = w.verify_ledger(path)
            self.assertTrue(ok)
            # tamper with the stored alert -> chain must fail
            text = open(path).read().replace("stale_validator", "stale_validatoX")
            open(path, "w").write(text)
            ok, _ = w.verify_ledger(path)
            self.assertFalse(ok)

    def test_grading_confirmed_and_cleared(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "ledger.jsonl")
            bad = snap([neuron(uid=1, is_validator=True, stake=1, emission=1,
                               vtrust=0.99, last_update=99_999)])
            w.append_receipts(path, w.scan_snapshot(bad), "2026-12-23T00:00:00Z")
            # fresh scan: validator fixed -> stale clears, nothing confirms it
            fixed = snap([neuron(uid=1, is_validator=True, stake=1, emission=1,
                                 vtrust=0.99, last_update=100)])
            stats = w.grade_ledger_scanned(path, w.scan_snapshot(fixed), {99},
                                           "2026-12-24T00:00:00Z")
            self.assertGreaterEqual(stats["cleared"], 1)
            self.assertEqual(w.scoreboard(w.load_ledger(path))["pending"], 0)


if __name__ == "__main__":
    unittest.main()
