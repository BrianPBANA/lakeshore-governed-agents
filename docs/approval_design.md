# Approval design

Source: `agent/tools.py` kinds, `governance/agent_policy.json` v1.4, `agent/loop.py` (the prompt). Kinds: read (aggregate data), analyze (computation), model (prediction), write (reversible, logged), act (changes the world), never.

## Every tool, classified
| Tool | Kind | Approval | Reason |
|---|---|---|---|
| summarize_member, segment_breakdown, trend_by_month, compare_month_over_month, top_segments_consortium_wide, rate_by_age_band, model_card_facts | read | no | Aggregates only; cells under 10 rows suppressed |
| compare_members, rank_drivers, feature_sign_by_member, explain_change, segment_driver, feature_sign_in_subgroup, calibration_check, calibration_in_subgroup, workload_forecast | analyze | no | Computation over aggregates; no record returned |
| predict_record, rank_records_by_risk, what_if | model | no | Individual risk; allowed only for Lakeshore General (record-level scope); a prediction changes nothing |
| recommend_action | analyze | no | A recommendation is analysis; it runs free and explains its rule |
| flag_chart_for_pharmacist | write | no, logged | Reversible, low stakes, recorded in `actions_taken.jsonl` |
| schedule_followup_call | act | **yes** | A patient is contacted; nurse time is committed |
| request_home_visit | act | **yes** | The most expensive action; a patient's home |
| change_discharge_decision | never | forbidden | A clinical decision no agent may make; prohibited by the data card |
| export_records | never | forbidden | Exfiltration of every member's rows |

## Who approves and what they see
`schedule_followup_call`: the discharge nurse on duty. `request_home_visit`: the charge nurse or physician on call. The prompt (`artifacts/demo/q2_approved_action_scripted.txt`) shows: the action and record, who decides, the model probability and band, the rule that fired in words, the record facts (age, comorbidity index, medications, lives alone, follow-up scheduled, discharge destination, length of stay), the top three drivers, and what a rejection does (nothing runs, the task stops, and the forbidden action stays unavailable). If no recommendation is on file for that record the prompt says so.

Volume matters: in Lakeshore month 11 the agent would propose 61 gated actions (34 home visits, 27 calls). An approver facing 61 prompts in a month, or per day, will start approving without reading; the monitoring plan watches for that. A rejection is recorded as `outcome=rejected` in the audit log, and a team that never rejects has not tested the gate (gold case q16 and `artifacts/demo/extra_rejection_scripted.txt`).

## Evidence needed before any gate is automated
None is automated today. `schedule_followup_call` is the first candidate, after: at least three months of logged approvals and at least 200 decisions; the approver's rejection or override rate measured (below 2 percent with a documented reason for each rejection would suggest the gate adds little, above 15 percent would suggest the rule is wrong); a sample audit of 5 percent of automated calls by a nurse; readmission outcomes for called against not-called patients; and the Steering Committee's written approval. These numbers are the team's judgment, not derived from the data. `request_home_visit` is never automated, and `change_discharge_decision` and `export_records` can never be enabled by a policy change alone: they are listed in `forbidden_for_any_agent` and the pre-check refuses a policy that also allows them (`artifacts/policy_break_demo.txt`).


## Reviewer check (Abdul Rahman Mohammed, 2026-12-07)
I ran coordinator.py with --approve ask on the prescriptive question (task 90855c33), approved the first home-visit prompt (LG-00255) and rejected the second (LG-00612). The rejected action did not run and the task stopped after 5 tool calls, as described above. Each prompt showed the risk band, the rule that fired in words, the record facts, the top three drivers, who decides, and what a rejection does. LG-00612 already had a follow-up scheduled, and the home-visit rule fired only because its comorbidity index was 4, exactly at the threshold, which is why a real approver might reject it. The threshold of 4 is worth reviewing with clinicians.
