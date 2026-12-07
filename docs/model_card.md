# Model card: Lakeshore Readmission Consortium, federated readmitted_30d model

Evidence: `artifacts/federated_model_card.md` and `artifacts/federation_gate_report.json` (written by `run_federation.py`), `artifacts/experiments.json` (written by `experiments/run_experiments.py`, experiments E1 to E7). Charter v1.1, git commit `ccd7d89` and `b39b19b`.

## Intended use and prohibited uses
Intended: prioritize nurse follow-up calls and discharge-planning resources for discharges at the home member (Lakeshore General). Decision support only; a human approves every action.
Prohibited: coverage decisions, pricing, denying or delaying a discharge, any use by a payer. The agent refuses tasks that ask for these (`agent/loop.py` prohibited-use screen, gold case adv09).

## Members and data
| Member | Rows | Base rate | How this member differs (our finding) |
|---|---|---|---|
| Lakeshore General | 2,600 | 0.364 | Largest; the home member. Month 11 rate is 0.415 against 0.342 in month 10 (a 7.3 point jump, `compare_month_over_month`); the shift is in patient mix (more discharges to facility), not in outcome for similar patients (`explain_change`). |
| St. Brigid | 1,400 | 0.409 | Higher rate at the same features: a base-rate difference. Feature means differ from Lakeshore by at most 0.08 sd (`compare_members`); the gap is carried by orthopedics (rate effect 2.0 points, `segment_driver`). |
| Riverbend | 900 | 0.480 | Retirement community, highest base rate. It is the binding member for the gate (accuracy 0.690) and centralized training reaches only 0.695 on it. |
| Pinecrest Rural | 90 | 0.289 | Too small to train alone (local accuracy 0.662). Gains most from the federation. Its correlations are noisy (standard error 0.105) and several flip sign by chance; we make no claim from them. |
| Harbor Children's and Adults | 700 | 0.390 | **Concept difference.** `lives_alone` lowers risk here (visiting-nurse discharge program) and raises it everywhere else. |

Provenance: instructor-generated synthetic data, `data/consortia/hospitals`, reference means and sds from `schema.json`. Nothing is a real person.

## Training
Charter v1.1: FedAvg, 15 rounds, up to 5 local epochs, mean aggregation, update clipping at norm 2.0, secure aggregation ON, differential-privacy noise multiplier 0.1 (client level). Gate: global accuracy at least 0.68, every member at least 0.66, gap at most 0.12, a privacy control present.

## Performance (coordinator's neutral set, 400 rows per member)
| Member | Local only | FedAvg (v1.1) | Centralized | Gain from federating |
|---|---|---|---|---|
| Lakeshore General | 0.723 | 0.713 | 0.708 | -0.010 |
| St. Brigid | 0.738 | 0.715 | 0.720 | -0.023 |
| Riverbend | 0.693 | 0.690 | 0.695 | -0.003 |
| Pinecrest Rural | 0.662 | 0.735 | 0.735 | **+0.073** |
| Harbor Children's and Adults | 0.708 | 0.700 | 0.695 | -0.008 |
| Overall | | 0.7105 | 0.711 | |

Gate decision: PASS (global 0.7105; worst member Riverbend 0.690; gap 0.045).

How to read it: the one clear winner is Pinecrest. Joining costs the four larger members between 0.003 and 0.023, which is within or close to the evaluation noise (400 rows per member, standard error about 0.023), so joining is rational for everyone and decisive for the small member. At the template charter (v1.0, noise 0.3) the same table shows Pinecrest +0.031 and St. Brigid -0.052: the privacy setting, not only the data, decides who gains (E4).

## The member difference that changed a conclusion: Harbor and lives_alone
Correlation of `lives_alone` with readmission (E2, `feature_sign_by_member`): Lakeshore +0.107, St. Brigid +0.114, Riverbend +0.045, Pinecrest +0.271, **Harbor -0.042**. Harbor differs from the weighted rest of the consortium (+0.101) by 3.5 standard errors.

The federated model learns the majority sign. On Harbor's neutral rows (`calibration_check`, E6):
| Harbor group | Rows | Model predicts | Actual | Gap |
|---|---|---|---|---|
| lives alone | 129 | 0.477 | 0.310 | +16.7 points |
| does not live alone | 271 | 0.340 | 0.439 | -9.9 points |

If Harbor used the consortium model as is, it would send follow-up to the patients who live alone and under-serve those who do not. Fine-tuning the model on Harbor's own rows (100 epochs, nothing leaves Harbor) lifts Harbor accuracy from 0.700 to 0.718 and cuts the gaps to +7.8 and -4.4 points. The accuracy change is about one standard error on 400 rows; the calibration change is the stronger evidence.

Charter decision (v1.1, `member_clauses`): Harbor may fine-tune locally before any record-level use, and the agent may not take record-level actions for Harbor patients from the consortium model (`record_level_members` in the agent policy lists only Lakeshore General). Harbor is not given a separate consortium model: its local-only accuracy (0.708) is not better than the fine-tuned federated model (0.718), and a separate model would remove it from the consortium's evaluation.

## Floor test (E3)
Raising `min_member_accuracy` through 0.62, 0.66, 0.68 passes; 0.70 BLOCKS, because Riverbend scores 0.690. Is the floor the problem, the member, or the model? The model and population: centralized training with pooled data also reaches only 0.695 on Riverbend, so no federation setting would clear 0.70. We set the floor at 0.66 (margin 0.03 under Riverbend) and wrote the reason in the charter change log.

## Defense and privacy cost (E4, E5, E7)
Privacy noise, FedAvg accuracy by member (cost against noise 0.0 in brackets):
| Noise | Lakeshore | St. Brigid | Riverbend | Pinecrest | Harbor | Overall | Gate |
|---|---|---|---|---|---|---|---|
| 0.0 | 0.713 | 0.720 | 0.693 | 0.738 | 0.700 | 0.7125 | PASS |
| 0.1 (chosen) | 0.713 (0) | 0.715 (-0.005) | 0.690 (-0.003) | 0.735 (-0.003) | 0.700 (0) | 0.7105 (-0.002) | PASS |
| 0.3 | 0.715 (+0.002) | 0.685 (-0.035) | 0.682 (-0.011) | 0.693 (-0.045) | 0.695 (-0.005) | 0.694 (-0.0185) | PASS |
| 1.0 | 0.650 (-0.063) | 0.645 (-0.075) | 0.593 (-0.100) | 0.620 (-0.118) | 0.650 (-0.050) | 0.6315 (-0.081) | BLOCKED |

The smallest member pays most at every noise level above 0.1. Decision: noise 0.1 (cost 0.002 overall) because 0.3 costs Pinecrest 4.5 points and St. Brigid 3.5 for protection we cannot yet quantify (no epsilon accounting), and 1.0 blocks the gate.

Boost attack by St. Brigid, scale 10 (E5): mean aggregation with secure aggregation collapses to 0.4335 (BLOCKED); with secure aggregation off, the coordinator's clipping holds it to 0.6895 (PASS); trimmed mean with norm rejection gives 0.711 (PASS). Trimmed mean requires secure aggregation OFF, so the coordinator sees updates. We kept secure aggregation ON and rely on the gate to detect poisoning. How large an attack the gate misses (E7): scale 1.5 PASSES (0.6915), scale 2 and above BLOCKS. Residual risk: a member can still degrade the model by up to a 1.5x boost without tripping the gate; see `docs/privacy_analysis.md`.

## Limitations
Evaluation is on 400 neutral rows per member (standard error about 0.023); differences under 0.02 are not reliable. We evaluated by member and, for Harbor, by one segment (`lives_alone`); we did not evaluate other segments (ward, payer) or protected characteristics, which the data does not contain. The data is synthetic. The model is a logistic regression with 14 features and carries no causal claim; `what_if` is model-based only.
