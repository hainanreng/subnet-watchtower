# Gap analysis vs Long Tail AI Agents winners (2026-12-23)

Source: CoinGecko winners article (Harvo, Outpost, Glass Box, Ranger,
crowd-tax) vs Subnet Watchtower v0.1. Internal working doc.

| Winner trait | Watchtower v0.1 | Gap | v0.2 action |
|---|---|---|---|
| Narrow painful problem (tax-loss harvesting, exit warnings) | "Subnet health monitor" — broad | Narrative too wide | Headline = stake behind dead validators: **136,736 alpha** behind 15 stale validators across 6 subnets (2026-12-23 scan) |
| Agent acts (auto-trade, one-tap exit, onchain guard) | Alert text + remediation only | No delivery, no operator loop | Webhook POST of digest JSON (only when new receipts), Markdown digest for Telegram/Discord/X |
| Deep sponsor data (onchain holders/pools/PnL) | Basic metagraph fields, 3 subnets | Shallow fields | Added coldkey/daily_rewards_usd/emission_usd/delegate_take; 6 subnets; new `coldkey_concentration` operator-cluster rule |
| Verifiable record (hash-anchored, public hit rate) | Hash chain + self-grading ✓ | No external timestamp anchor; nothing graded yet | `anchor` command pins head hash in `data/anchor.json` for git-history timestamping; 48h grading cron accumulates history |
| Real running evidence (mainnet trades, thousands of samples) | 1 scan, 10 alerts | Thin evidence | 6-subnet scan, 24 receipts, committed snapshot + digest; scheduled scans continue |
| Distribution (Telegram, MCP, Blinks) | Static dashboard only | No channel | MCP stdio server (`watchtower.py mcp`: scoreboard/verify/scan tools for other agents) + webhook + digest |

## Honest limits found while fixing
- `delegate_take` is percent units with a standard 18% max — a
  "high take" rule fired 66 noise alerts; rule removed, field kept.
  The noisy ledger was archived (`data/ledger-v01-archive.jsonl`),
  not edited; the live ledger restarted clean the same day.
- Stale validators collect ~$0/day in USD terms; the real exposure is
  the stake delegated behind them, so that is the headline number.
- Still missing vs winners: no onchain anchor transaction (needs a
  funded wallet — out of free/no-card scope), no outcome grading v2
  yet, hosted scoreboard page pending.
