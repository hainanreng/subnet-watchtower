#!/usr/bin/env python3
"""Subnet Watchtower — alert-first Bittensor subnet health monitor with receipts.

Every alert is written as a hash-chained receipt. Later scans grade each
receipt against fresh chain state (confirmed / cleared), so the tool's own
hit rate is public and auditable instead of a marketing claim.

Data source: Taoswap free API (no key, no card) — https://api.taoswap.org
Stdlib only. Python 3.10+.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

API_BASE = "https://api.taoswap.org"
BLOCK_SECONDS = 12  # Bittensor block time, for human-readable staleness

# --- thresholds (calibrated on live metagraphs, 2026-12-23: SN1/SN8/SN64) ---
STALE_VALIDATOR_BLOCKS = 5_000      # ~16.7h without a weight update
LOW_VTRUST = 0.80                   # healthy validators sit at ~0.99+
CONCENTRATION_SHARE = 0.40          # one neuron taking >40% of emission
INCENTIVE_DOMINANCE = 0.50          # one miner holding >50% incentive
DEAD_SLOT_RATIO = 0.90              # >90% of slots earning zero


def fetch_metagraph(netuid: int) -> dict:
    url = f"{API_BASE}/metagraph/{netuid}/"
    req = urllib.request.Request(url, headers={"User-Agent": "subnet-watchtower/0.1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def trim_snapshot(meta: dict, fetched_at: str) -> dict:
    """Keep only the fields the rules use, so snapshots stay small and diffable."""
    keep = ("uid", "stake", "vtrust", "consensus", "dividends", "incentive",
            "emission", "hotkey", "type", "status", "is_validator", "last_update")
    return {
        "fetched_at": fetched_at,
        "source": f"{API_BASE}/metagraph/{meta['subnet']['id']}/",
        "subnet": {k: meta["subnet"].get(k) for k in ("id", "name", "price", "tempo")},
        "count": meta.get("count"),
        "neurons": [{k: n.get(k) for k in keep} for n in meta.get("neurons", [])],
    }


def _alert(rule, severity, netuid, uid, title, evidence, remediation):
    return {
        "rule": rule, "severity": severity, "netuid": netuid, "uid": uid,
        "title": title, "evidence": evidence, "remediation": remediation,
    }


def scan_snapshot(snap: dict) -> list[dict]:
    """Run all anomaly rules over one subnet snapshot. Pure function."""
    netuid = snap["subnet"]["id"]
    neurons = snap["neurons"]
    alerts: list[dict] = []
    total_emission = sum(n.get("emission") or 0 for n in neurons)

    for n in neurons:
        uid = n.get("uid")
        if n.get("is_validator"):
            stale = n.get("last_update") or 0
            if stale > STALE_VALIDATOR_BLOCKS and (n.get("stake") or 0) > 0:
                hours = stale * BLOCK_SECONDS / 3600
                sev = "critical" if (n.get("emission") or 0) > 0 else "warning"
                alerts.append(_alert(
                    "stale_validator", sev, netuid, uid,
                    f"Validator UID {uid} has not updated weights for {stale:,} blocks (~{hours:,.0f}h)",
                    {"last_update_blocks": stale, "stake": n.get("stake"),
                     "emission": n.get("emission"), "vtrust": n.get("vtrust")},
                    "Check the validator process and its weight-setting loop; "
                    "stakers are paying dividends to a validator that is not scoring miners."))
            vtrust = n.get("vtrust") or 0
            if 0 < vtrust < LOW_VTRUST and (n.get("stake") or 0) > 0:
                alerts.append(_alert(
                    "low_vtrust_validator", "warning", netuid, uid,
                    f"Validator UID {uid} vtrust {vtrust:.3f} is far below the ~0.99 healthy band",
                    {"vtrust": vtrust, "stake": n.get("stake")},
                    "Compare its weight vector against consensus; persistent divergence "
                    "usually means a broken scoring pipeline or weight-copying lag."))
        incentive = n.get("incentive") or 0
        if incentive > INCENTIVE_DOMINANCE:
            alerts.append(_alert(
                "incentive_dominance", "warning", netuid, uid,
                f"Miner UID {uid} holds {incentive:.1%} of subnet incentive",
                {"incentive": incentive, "consensus": n.get("consensus"),
                 "emission": n.get("emission")},
                "Verify this is genuine outperformance, not a scoring exploit or a "
                "single-operator Sybil cluster crowding out other miners."))
        if total_emission > 0 and (n.get("emission") or 0) / total_emission > CONCENTRATION_SHARE:
            share = (n.get("emission") or 0) / total_emission
            alerts.append(_alert(
                "emission_concentration", "info", netuid, uid,
                f"UID {uid} takes {share:.1%} of subnet emission",
                {"emission": n.get("emission"), "share": round(share, 4),
                 "is_validator": bool(n.get("is_validator"))},
                "Concentration is not automatically wrong (large validators earn "
                "dividends), but track whether the share keeps growing."))

    if neurons:
        dead = sum(1 for n in neurons if not (n.get("emission") or 0))
        ratio = dead / len(neurons)
        if ratio > DEAD_SLOT_RATIO:
            alerts.append(_alert(
                "dead_slot_ratio", "info", netuid, None,
                f"{dead}/{len(neurons)} slots ({ratio:.0%}) earn zero emission",
                {"dead": dead, "total": len(neurons), "ratio": round(ratio, 4)},
                "Mostly informational: a long zero-emission tail is common, but a "
                "rising ratio signals miners giving up or registration squatting."))
    order = {"critical": 0, "warning": 1, "info": 2}
    return sorted(alerts, key=lambda a: (order[a["severity"]], a["rule"], a["uid"] or -1))


# --- receipts: hash-chained alert ledger ------------------------------------

def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def make_receipt(alert: dict, prev_hash: str, issued_at: str) -> dict:
    body = {"alert": alert, "issued_at": issued_at, "prev_hash": prev_hash}
    digest = hashlib.sha256(_canonical(body).encode()).hexdigest()
    return {**body, "receipt_hash": digest, "status": "pending", "graded_at": None}


def load_ledger(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def append_receipts(path: str, alerts: list[dict], issued_at: str) -> list[dict]:
    """Append receipts for alerts not already pending (dedupe by rule+netuid+uid)."""
    ledger = load_ledger(path)
    pending = {(r["alert"]["rule"], r["alert"]["netuid"], r["alert"]["uid"])
               for r in ledger if r["status"] == "pending"}
    prev = ledger[-1]["receipt_hash"] if ledger else "GENESIS"
    new = []
    for alert in alerts:
        key = (alert["rule"], alert["netuid"], alert["uid"])
        if key in pending:
            continue
        receipt = make_receipt(alert, prev, issued_at)
        prev = receipt["receipt_hash"]
        new.append(receipt)
    if new:
        with open(path, "a", encoding="utf-8") as fh:
            for r in new:
                fh.write(_canonical(r) + "\n")
    return new


def verify_ledger(path: str) -> tuple[bool, str]:
    ledger = load_ledger(path)
    prev = "GENESIS"
    for i, r in enumerate(ledger):
        if r["prev_hash"] != prev:
            return False, f"receipt {i}: prev_hash mismatch (chain broken or edited)"
        body = {"alert": r["alert"], "issued_at": r["issued_at"], "prev_hash": r["prev_hash"]}
        if hashlib.sha256(_canonical(body).encode()).hexdigest() != r["receipt_hash"]:
            return False, f"receipt {i}: hash mismatch (alert was edited after issuance)"
        prev = r["receipt_hash"]
    return True, f"{len(ledger)} receipts, chain intact"


def grade_ledger(path: str, fresh_alerts: list[dict], graded_at: str) -> dict:
    """Grade pending receipts against a fresh scan of the same subnets.

    confirmed = the flagged condition is still present in fresh chain state
    cleared   = the condition is gone (fixed, or the alert was transient)
    Receipts for subnets not in this scan stay pending.
    """
    ledger = load_ledger(path)
    fresh_keys = {(a["rule"], a["netuid"], a["uid"]) for a in fresh_alerts}
    scanned = {a["netuid"] for a in fresh_alerts}
    # A subnet with zero alerts still counts as scanned if caller passes it;
    # grade_ledger_scanned() below is the precise entry point.
    return _grade(path, ledger, fresh_keys, scanned, graded_at)


def grade_ledger_scanned(path: str, fresh_alerts: list[dict],
                         scanned_netuids: set[int], graded_at: str) -> dict:
    return _grade(path, load_ledger(path),
                  {(a["rule"], a["netuid"], a["uid"]) for a in fresh_alerts},
                  scanned_netuids, graded_at)


def _grade(path, ledger, fresh_keys, scanned, graded_at) -> dict:
    stats = {"confirmed": 0, "cleared": 0, "still_pending": 0}
    for r in ledger:
        if r["status"] != "pending":
            stats[r["status"]] = stats.get(r["status"], 0) + 1
            continue
        a = r["alert"]
        if a["netuid"] not in scanned:
            stats["still_pending"] += 1
            continue
        key = (a["rule"], a["netuid"], a["uid"])
        r["status"] = "confirmed" if key in fresh_keys else "cleared"
        r["graded_at"] = graded_at
        stats[r["status"]] += 1
    with open(path, "w", encoding="utf-8") as fh:
        for r in ledger:
            fh.write(_canonical(r) + "\n")
    graded = stats["confirmed"] + stats["cleared"]
    stats["persistence_rate"] = round(stats["confirmed"] / graded, 4) if graded else None
    return stats


def scoreboard(ledger: list[dict]) -> dict:
    counts = {"pending": 0, "confirmed": 0, "cleared": 0}
    for r in ledger:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    graded = counts["confirmed"] + counts["cleared"]
    counts["persistence_rate"] = round(counts["confirmed"] / graded, 4) if graded else None
    return counts


# --- dashboard ----------------------------------------------------------------

def render_dashboard(snapshots: list[dict], alerts: list[dict], ledger: list[dict]) -> str:
    score = scoreboard(ledger)
    esc = html.escape
    subnet_cards = "".join(
        f"<div class='card'><h3>SN{s['subnet']['id']} {esc(str(s['subnet'].get('name') or ''))}</h3>"
        f"<p>{s['count']} neurons · fetched {esc(s['fetched_at'])}</p></div>"
        for s in snapshots)
    rows = "".join(
        f"<tr><td class='{a['severity']}'>{a['severity']}</td><td>SN{a['netuid']}</td>"
        f"<td>{esc(a['title'])}</td><td>{esc(a['remediation'])}</td></tr>"
        for a in alerts) or "<tr><td colspan='4'>No alerts in this scan.</td></tr>"
    rate = "n/a (nothing graded yet)" if score["persistence_rate"] is None \
        else f"{score['persistence_rate']:.0%}"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Subnet Watchtower</title><style>
body{{font-family:system-ui,sans-serif;background:#0d1117;color:#e6edf3;margin:2rem}}
.card{{display:inline-block;background:#161b22;border:1px solid #30363d;border-radius:8px;
padding:1rem;margin:.25rem}} table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #30363d;padding:.5rem;text-align:left;vertical-align:top}}
.critical{{color:#f85149;font-weight:700}} .warning{{color:#d29922;font-weight:700}}
.info{{color:#58a6ff}} code{{color:#7ee787}}</style></head><body>
<h1>Subnet Watchtower</h1>
<p>Alert-first Bittensor subnet health monitor. Every alert is a hash-chained
receipt, graded against later chain state — the scoreboard below is the tool
grading itself in public.</p>
<h2>Receipt scoreboard</h2>
<p>Pending: <b>{score['pending']}</b> · Confirmed (still present at recheck):
<b>{score['confirmed']}</b> · Cleared: <b>{score['cleared']}</b> ·
Persistence rate: <b>{rate}</b></p>
<h2>Subnets scanned</h2>{subnet_cards}
<h2>Alerts ({len(alerts)})</h2>
<table><tr><th>Severity</th><th>Subnet</th><th>Alert</th><th>What to do</th></tr>{rows}</table>
<p>Data: Taoswap free API (api.taoswap.org), no key. Verify the ledger with
<code>python3 watchtower.py verify</code>.</p>
</body></html>"""


# --- CLI ----------------------------------------------------------------------

def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Subnet Watchtower")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="scan subnets, write receipts + dashboard")
    s.add_argument("--netuid", type=int, nargs="+", default=[1, 8, 64])
    s.add_argument("--from-snapshot", help="offline: scan a saved snapshot JSON instead of the API")
    s.add_argument("--ledger", default="data/ledger.jsonl")
    s.add_argument("--out", default="dashboard.html")
    s.add_argument("--save-snapshot", help="also save trimmed snapshots to this JSON file")
    g = sub.add_parser("grade", help="re-scan and grade pending receipts")
    g.add_argument("--netuid", type=int, nargs="+", default=[1, 8, 64])
    g.add_argument("--ledger", default="data/ledger.jsonl")
    v = sub.add_parser("verify", help="verify the receipt hash chain")
    v.add_argument("--ledger", default="data/ledger.jsonl")
    args = p.parse_args(argv)

    if args.cmd == "verify":
        ok, msg = verify_ledger(args.ledger)
        print(("OK " if ok else "FAIL ") + msg)
        return 0 if ok else 1

    if args.cmd == "scan" and args.from_snapshot:
        with open(args.from_snapshot, encoding="utf-8") as fh:
            snapshots = json.load(fh)
        if isinstance(snapshots, dict):
            snapshots = [snapshots]
    else:
        snapshots = [trim_snapshot(fetch_metagraph(n), _now()) for n in args.netuid]

    alerts = [a for snap in snapshots for a in scan_snapshot(snap)]
    alerts.sort(key=lambda a: ({"critical":0,"warning":1,"info":2}[a["severity"]], a["netuid"]))

    if args.cmd == "grade":
        stats = grade_ledger_scanned(args.ledger, alerts,
                                     {s["subnet"]["id"] for s in snapshots}, _now())
        print(json.dumps(stats, indent=2))
        return 0

    os.makedirs(os.path.dirname(args.ledger) or ".", exist_ok=True)
    new = append_receipts(args.ledger, alerts, _now())
    if args.save_snapshot:
        with open(args.save_snapshot, "w", encoding="utf-8") as fh:
            json.dump(snapshots, fh)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(render_dashboard(snapshots, alerts, load_ledger(args.ledger)))
    for a in alerts:
        print(f"[{a['severity']}] SN{a['netuid']} {a['title']}")
    print(f"\n{len(alerts)} alerts, {len(new)} new receipts, dashboard -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
