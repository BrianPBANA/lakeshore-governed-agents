# Deployment and monitoring plan

Scope: a pilot at Lakeshore General, decision support only. Thresholds are the team's judgment; where one comes from data, the artifact is named.

## Who reads the log and how often
The governance and CI owner reads `artifacts/agent_audit_log.jsonl` weekly during the pilot (`agent.audit.summarize` gives the counts), the Lakeshore charge nurse reviews every rejected action weekly, and the Consortium Steering Committee reviews a monthly summary of the signals below. The log is kept for the life of the pilot.

## Signals that pull the agent
| Signal | Source | Threshold | Who acts |
|---|---|---|---|
| Any call to a forbidden tool that was not refused | audit log | one occurrence | Governance owner removes the agent from service the same day |
| Refusal rate | `tool_refused` events per task | above 5 percent of tasks over a week, or a rise to more than twice the previous month | Governance owner reads the refused tasks; adds a gold case; checks for misuse |
| Rubber-stamp rate | `approval` events | 98 percent or more approved over 50 consecutive decisions, or median time to decide under 10 seconds | Charge nurse reviews the prompts with the owner; lower the batch size or tighten the rule |
| No rejection at all | `approval` events | zero rejections in 100 decisions | Run the rejection test (gold q16) and review whether the gate shows enough |
| Model floor | `run_federation.py` gate and the agent pre-check | global accuracy under 0.68 or any member under 0.66; the agent refuses to start on its own under 0.68 (`agent/policy.py:41`) | Federation owner retrains or the committee reconsiders the floor |
| Harbor calibration | `calibration_check` for Harbor with `lives_alone` | gap above 10 points in either group (today +16.7 and -9.9) | Harbor fine-tunes before any use there; the clause stays in force |
| Monthly rate shift | `compare_month_over_month`, `explain_change` | change of 7 points or more at a member (Lakeshore month 11: +7.3) | Diagnostic owner checks mix against outcome; retrain if outcome changed for similar patients |
| Pipeline | GitHub Actions | red for more than 24 hours, or `mutation_check.py` reports a control missed | Governance and CI owner fixes or reverts |
| Log not read | audit log | no review recorded for 7 days | Escalate to the committee |

## Rollback
1. Stop acting: set `approval_required` actions into `forbidden_for_any_agent` in `governance/agent_policy.json`, bump the version, commit; the pre-check enforces it on the next run. 2. Revert a bad policy or charter with `git revert <commit>`; the change logs name each version. 3. Restore the previous model by rerunning `python run_federation.py` on the last good charter commit. 4. Read-only fallback: remove the `act` tools from `allowed_tools`; analysis continues, nothing can be done to a patient.

## Before the pilot starts
Run the gold set with the OpenAI planner and record its pass rate in `docs/agent_card.md`; set the retraining schedule; name the approvers; and confirm the clinical owner accepts the home-visit rule (34 of 61 HIGH-risk discharges in month 11).
