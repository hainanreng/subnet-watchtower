# Subnet Watchtower

**Your stake may be delegated to a validator that stopped scoring miners
weeks ago. Subnet Watchtower finds them — 136,736 alpha sat behind 15 stale
validators across 6 subnets on 2026-12-23 — and every alert is a
hash-chained receipt, graded against later chain state, so the tool's own
hit rate is public before you trust it with your stake.**

Track: **Track 2 — Tools & Infrastructure** (monitoring & analytics),
2026 Bittensor Global Hackathon (HackQuest).

## Why receipts?

Subnet dashboards are plentiful; trustworthy alerts are not. An operator who
gets paged at 3am needs to know: *when this tool cries wolf, how often is it
right?* Watchtower answers with evidence instead of claims:

1. **Scan** live metagraphs (Taoswap free API, no key, no card).
2. **Receipt** — each alert is appended to a SHA-256 hash-chained ledger.
   Editing or deleting an old alert breaks the chain (`verify` catches it).
3. **Grade** — later scans re-check every pending receipt against fresh
   chain state: `confirmed` (condition still present) or `cleared` (gone).
4. **Scoreboard** — the dashboard shows pending / confirmed / cleared and the
   persistence rate. The tool grades itself in public.

## What it catches (v0.1, calibrated on live SN1/SN8/SN64 data, 2026-12-23)

| Rule | Signal |
|---|---|
| `stale_validator` | Validator hasn't updated weights for >5,000 blocks (~16.7h); **critical** if it is still earning emission |
| `low_vtrust_validator` | vtrust < 0.80 while healthy validators sit at ~0.99+ |
| `incentive_dominance` | One miner holds >50% of subnet incentive |
| `emission_concentration` | One UID takes >40% of subnet emission |
| `dead_slot_ratio` | >90% of slots earn zero emission |
| `coldkey_concentration` | One operator (coldkey) runs ≥3 UIDs taking >50% of emission |

First live scan (2026-12-23, SN1 Apex / SN8 Vanta / SN64 Chutes) produced
10 alerts, including a critical: an SN8 validator that had not updated
weights for 15,305 blocks (~51h) while still earning emission, and an SN8
miner holding 95.3% of incentive. Snapshot committed at
`data/snapshot-2026-12-23.json` so anyone can reproduce that scan offline.

Every alert ships with a plain-language **remediation** ("what to do"), not
just a red number.

## Run it

Stdlib-only Python 3.10+. No dependencies, no API key, no wallet, no card.

```bash
# live scan of SN1, SN8, SN64 -> receipts + dashboard.html
python3 watchtower.py scan --netuid 1 8 64

# reproduce the committed 2026-12-23 scan offline
python3 watchtower.py scan --from-snapshot data/snapshot-2026-12-23.json

# re-scan later and grade pending receipts
python3 watchtower.py grade --netuid 1 8 64

# verify nobody edited the alert history
python3 watchtower.py verify

# pin the ledger head hash for git-history timestamping (data/anchor.json)
python3 watchtower.py anchor

# alert digest + webhook delivery (URL stays in env, never in the repo)
python3 watchtower.py scan --digest data/digest-latest.md \
    --webhook-env WATCHTOWER_WEBHOOK_URL

# MCP server over stdio: other agents can query scoreboard/verify/scan
python3 watchtower.py mcp

# tests (synthetic fixtures, labelled as such)
python3 -m unittest discover -s tests -v
```

Open `dashboard.html` for the scoreboard + alerts table.

## Roadmap (hackathon period)

- [x] v0.1 rules + receipts + grading + dashboard on real data (2026-12-23)
- [x] v0.2: stake-at-risk headline, coldkey-cluster rule, webhook + digest
      delivery, MCP server, git-anchored ledger head (2026-12-23)
- [ ] Scheduled scans so receipts accumulate a real grading history (running)
- [ ] Weight-vector divergence rule (needs full metagraph weights; SDK fallback)
- [ ] Outcome grading v2: did emission actually drop after the alert?
- [ ] Hosted public scoreboard page

## Disclosure (pre-existing work)

Built during the hackathon starting 2026-12-23. The author previously built
two alert-panel agents for other hackathons (Rewards Hunter, Long Tail
Hunter); the *concept* — watch a system, alert a human — carries over, but
this codebase is new: Bittensor metagraph rules, the hash-chained receipt
ledger, and self-grading did not exist in those projects and no code was
copied from them. Judges: everything in this repo is the new work.

## Data source & limits

Taoswap API (`api.taoswap.org`) is free with no key but carries no uptime
commitment; the official Bittensor SDK reading finney directly is the
planned fallback. `last_update` is interpreted as blocks since the
validator's last weight update (cross-checked against `last_update_block`
vs `updated_at_block` in the API response). Persistence grading proves an
alerted condition was real and durable; it does not by itself prove the
alert prevented a loss — that is what outcome grading v2 is for.
