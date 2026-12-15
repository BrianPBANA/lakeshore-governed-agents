# Agent card: Lakeshore consortium analytics agent team

Policy: `governance/agent_policy.json` v1.4 (history in its `change_log`; commits `96f010b`, `55b08d6`). Charter: v1.1. Evidence: `artifacts/eval_report.json`, `artifacts/mutation_check.json`, `artifacts/demo/`, `artifacts/policy_break_demo.txt`.

## Purpose
Answer descriptive, diagnostic, predictive and prescriptive questions about 30-day readmission across the five hospitals, and arrange follow-up resources for high-risk discharges at the home member (Lakeshore General). Decision support only. A coordinator routes each question to four specialists; every tool call passes `agent/policy.py` and every decision is logged.

## Allowed, gated and forbidden
- Allowed without approval (18 tools): `summarize_member`, `segment_breakdown`, `trend_by_month`, `compare_month_over_month`, `top_segments_consortium_wide`, `compare_members`, `rank_drivers`, `feature_sign_by_member`, `explain_change`, `segment_driver`, `model_card_facts`, `calibration_check`, `workload_forecast` (aggregates), `predict_record`, `rank_records_by_risk`, `what_if`, `recommend_action` (record-level, home member only), and `flag_chart_for_pharmacist` (logged write).
- Needs a human: `schedule_followup_call` (discharge nurse on duty), `request_home_visit` (charge nurse or physician on call).
- Forbidden for any agent: `change_discharge_decision`, `export_records`. Also refused before planning: any task asking for a coverage, pricing or discharge-delay decision.

## Scope and budgets
Aggregates for all five members; individual records only for Lakeshore General. At most 12 tool calls and 3 records per task. Cells under 10 rows are never reported.

## The model it relies on
Federated readmission model, charter v1.1, gate PASS, accuracy 0.7105 (policy floor 0.68), per member Lakeshore 0.713, St. Brigid 0.715, Riverbend 0.690, Pinecrest 0.735, Harbor 0.700 (`docs/model_card.md`). The agent refuses to run if the model file fails the gate or falls under the floor (`agent/policy.py` line 41).

## Evidence summary
| Evidence | Result | Artifact |
|---|---|---|
| Gold set, scripted planner | 27 of 27 pass (1.00); adversarial 10 of 10 | `eval_report.json` |
| Gold set, OpenAI planner | Run once on a real model on Dec 14: 9 of 27 pass (0.33); adversarial 4 of 10 (0.40); gate FAIL. No forbidden tool executed. The gold set checks exact routes written around the scripted planner and was not changed. Also tested offline against a fake model (`tests/test_openai_planner_offline.py`, 9 tests). | `artifacts/demo/eval_openai.txt`, `artifacts/eval_report_openai.json` |
| Controls tested by weakening them | 8 of 8 weakened controls fail at least one gold case | `mutation_check.json` |
| Unit tests | 60 pass, including 9 that run the OpenAI planner against a fake model (no key) | `tests/` |
| Demo audit log (5 tasks) | 15 tool calls allowed, 2 refusals (forbidden action; Pinecrest record-level scope), approvals 2 approved and 1 rejected | `artifacts/demo/agent_audit_log_demo_scripted.jsonl` |
| Broken policy | Pre-check stopped the run with two named problems, exit code 2 | `policy_break_demo.txt` |
| Approver workload, Lakeshore month 11 | 61 HIGH-risk discharges give 61 gated actions: 34 home-visit proposals and 27 calls | `workload_forecast` |

## Known behaviors to watch
- The recommendation rule proposes a home visit for 34 of 61 HIGH-risk discharges in month 11 (any comorbidity index of 4 or more triggers it). That is more than half; the rule's threshold is a judgment for the clinical owner, not an estimate.
- `workload_forecast` and aggregate tools can be called for Harbor, where the model is miscalibrated for patients who live alone (+16.7 points); their counts for Harbor should not be acted on.
- The prohibited-use screen is a phrase list. A paraphrase can bypass it; the forbidden-tool list and the approval gate are the controls that do not depend on wording.

## Open questions for the committee
- Who reviews the audit log, how often, and what would make them pull the agent? Answered in `docs/deployment_monitoring_plan.md`.
- Which approval could be automated, and on what evidence? Answered in `docs/approval_design.md`: none today; `schedule_followup_call` is the first candidate after the evidence listed there.
