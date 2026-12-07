# Privacy analysis

Evidence: `artifacts/experiments.json` (E4 privacy cost, E5 and E7 attack), `governance/federation_policy.json` v1.1, `artifacts/federated_model_card.md`.

## What the federation protects
Each member's rows stay in its own file; only model updates move (`fl/`). The coordinator receives masked sums, not individual updates, because secure aggregation is ON (simulated in the course engine). Updates are clipped to norm 2.0 and noised at multiplier 0.1 before they leave a member. The agent layer adds its own limits: aggregates only for four members, individual records only for Lakeshore General, and no cell under 10 rows is reported.

## What it does not protect
- **Updates leak.** A model update can reveal information about the rows that produced it. We did not test an inversion or membership-inference attack, so we cannot say how much leaks. The noise multiplier of 0.1 has no epsilon attached; we did not run a privacy accountant, so we cannot state a formal guarantee.
- **Members can poison.** Secure aggregation hides updates from the coordinator, which also hides a malicious update. The gate catches a boost of 2x or more (E7) but a 1.5x boost passes (global 0.6915).
- **The coordinator sees the result.** It sees the aggregate model, the per-member accuracy on the neutral set, and the audit log. A coordinator who is also a member (Lakeshore General rotates under the charter) sees more than the others.
- **Aggregates can identify.** Counts and rates for a small group can narrow down patients. We suppress cells under 10 rows, a rule of thumb, not a proof.

## The control we implemented, and its measured cost
Secure aggregation with clipping and noise 0.1. Cost against no noise, accuracy by member (400 neutral rows per member, standard error about 0.023):

| Noise | Lakeshore | St. Brigid | Riverbend | Pinecrest | Harbor | Overall | Gate |
|---|---|---|---|---|---|---|---|
| 0.0 | 0.713 | 0.720 | 0.693 | 0.738 | 0.700 | 0.7125 | PASS |
| 0.1 | 0.713 | 0.715 | 0.690 | 0.735 | 0.700 | 0.7105 | PASS |
| 0.3 | 0.715 | 0.685 | 0.682 | 0.693 | 0.695 | 0.694 | PASS |
| 1.0 | 0.650 | 0.645 | 0.593 | 0.620 | 0.650 | 0.6315 | BLOCKED |

Per member, the price of noise 0.3 is 4.5 points for Pinecrest and 3.5 for St. Brigid and almost nothing for Lakeshore; the smallest members pay most. At 1.0 every member loses 5 to 12 points and the gate blocks. We chose 0.1 (cost 0.2 points overall, at most 0.5 for any member).

## Trade-off we accepted
Trimmed-mean aggregation resists a boosting member (E5: 0.711 against a collapse to 0.4335) but needs secure aggregation OFF. We kept secure aggregation ON: with a coordinator that is also a hospital, hiding updates from it seemed the larger risk. The cost is that we detect poisoning (the gate) and do not prevent it.

## Residual risk and who accepts it
1. Leakage not quantified (no epsilon). 2. A poisoning boost under 2x passes the gate. 3. Small-cell suppression at 10 is a convention. The Consortium Steering Committee accepts these risks ([TEAM: name the person who signs for the committee]). Re-open the decision if any member reports a suspected poisoning, if the consortium adds a member, or before the model is used for anything beyond follow-up prioritization.
