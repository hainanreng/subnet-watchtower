# Subnet Watchtower — pitch (Track 2, Tools & Infrastructure)

**One-liner:** Alert-first subnet health monitor where every alert is a
hash-chained receipt graded against later chain state, so operators can see
the tool's hit rate before trusting it.

**Problem.** Validators silently stop setting weights while still collecting
dividends; one miner quietly takes 95% of incentive. Existing dashboards
show numbers — nobody proves their alerts were right. Operators either
watch panels manually or ignore noisy bots.

**Evidence it is real.** First live scan, 2026-12-23 (SN1/SN8/SN64, Taoswap
free API): 10 alerts, 1 critical — SN8 validator, no weight update for
15,305 blocks (~51h), still earning. Snapshot committed for reproduction.

**Differentiation.** Receipts + public self-grading. Competitor monitors
alert; Watchtower keeps score on itself, tamper-evidently.

**Customers / GTM.** Subnet owners, validators, and large stakers first
(free public scoreboard as the funnel); paid tier = private subnets,
webhook/Telegram delivery, outcome grading. No token, no custody, no wallet
needed to use it.

**Ask / next.** Ship scheduled grading history through the hackathon, then
onboard 3 subnet teams as design partners.
