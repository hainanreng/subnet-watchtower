# Subnet Watchtower digest — 2026-12-23T12:49:07Z

**136,736 alpha stake** sits behind 15 stale validator(s) (1 critical) that stopped updating weights; ~$0/day still flows to them.
Receipt scoreboard: 24 pending · 0 confirmed · 0 cleared.

- 🔴 **SN8** Validator UID 148 has not updated weights for 18,295 blocks (~61h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN1** Miner UID 248 holds 55.9% of subnet incentive
  - Do: Verify this is genuine outperformance, not a scoring exploit or a single-operator Sybil cluster crowding out other miners.
- 🟠 **SN1** Validator UID 65 has not updated weights for 187,369 blocks (~625h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN1** Validator UID 206 has not updated weights for 87,349 blocks (~291h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN8** Miner UID 117 holds 95.3% of subnet incentive
  - Do: Verify this is genuine outperformance, not a scoring exploit or a single-operator Sybil cluster crowding out other miners.
- 🟠 **SN8** Validator UID 229 has not updated weights for 7,299,457 blocks (~24,332h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN19** Validator UID 41 has not updated weights for 586,388 blocks (~1,955h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN19** Validator UID 65 has not updated weights for 980,647 blocks (~3,269h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN19** Validator UID 201 has not updated weights for 655,008 blocks (~2,183h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN19** Validator UID 216 has not updated weights for 496,168 blocks (~1,654h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN62** Miner UID 78 holds 100.0% of subnet incentive
  - Do: Verify this is genuine outperformance, not a scoring exploit or a single-operator Sybil cluster crowding out other miners.
- 🟠 **SN62** Validator UID 23 has not updated weights for 304,237 blocks (~1,014h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN62** Validator UID 45 has not updated weights for 587,665 blocks (~1,959h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN62** Validator UID 91 has not updated weights for 294,874 blocks (~983h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN62** Validator UID 131 has not updated weights for 72,116 blocks (~240h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN62** Validator UID 166 has not updated weights for 492,972 blocks (~1,643h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN62** Validator UID 214 has not updated weights for 321,212 blocks (~1,071h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🟠 **SN64** Validator UID 76 has not updated weights for 554,898 blocks (~1,850h)
  - Do: Check the validator process and its weight-setting loop; stakers are paying dividends to a validator that is not scoring miners.
- 🔵 **SN1** 245/256 slots (96%) earn zero emission
  - Do: Mostly informational: a long zero-emission tail is common, but a rising ratio signals miners giving up or registration squatting.
- 🔵 **SN1** UID 252 takes 53.6% of subnet emission
  - Do: Concentration is not automatically wrong (large validators earn dividends), but track whether the share keeps growing.
- 🔵 **SN8** UID 117 takes 47.6% of subnet emission
  - Do: Concentration is not automatically wrong (large validators earn dividends), but track whether the share keeps growing.
- 🔵 **SN56** 235/256 slots (92%) earn zero emission
  - Do: Mostly informational: a long zero-emission tail is common, but a rising ratio signals miners giving up or registration squatting.
- 🔵 **SN62** 245/256 slots (96%) earn zero emission
  - Do: Mostly informational: a long zero-emission tail is common, but a rising ratio signals miners giving up or registration squatting.
- 🔵 **SN62** UID 148 takes 63.3% of subnet emission
  - Do: Concentration is not automatically wrong (large validators earn dividends), but track whether the share keeps growing.

Every alert above is a hash-chained receipt; verify with `python3 watchtower.py verify`.
