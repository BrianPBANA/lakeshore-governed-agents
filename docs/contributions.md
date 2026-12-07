# Individual contribution statements

**This file is a scaffold, not the statements.** The reference build was written by one author, so it cannot claim any person's work. Each team member writes their own paragraph from the four prompts below. Claim what `git log --author="<you>"` shows; the grader reads the two side by side.

## Roles (one owner per specialist, one for governance and CI, everyone on the coordinator)
| Role | Files and tools it owns | Person |
|---|---|---|
| Federation owner | `governance/federation_policy.json`, `run_federation.py`, `experiments/run_experiments.py`, `docs/model_card.md`, `docs/privacy_analysis.md` | Myong Brian Pak |
| Descriptive owner | `specialists/descriptive.py` (`compare_month_over_month`, `top_segments_consortium_wide`) | Myong Brian Pak |
| Diagnostic owner | `specialists/diagnostic.py` (`feature_sign_by_member`, `explain_change`, `segment_driver`) | Myong Brian Pak |
| Predictive owner | `specialists/predictive.py` (`calibration_check`, `what_if`) | Myong Brian Pak |
| Prescriptive owner | `specialists/prescriptive.py` (`recommend_action` rule, `workload_forecast`), `docs/approval_design.md` | Myong Brian Pak |
| Governance and CI owner | `governance/agent_policy.json`, `evaluation/`, `.github/workflows/ci.yml`, `docs/risk_register.md`, `docs/agent_card.md`, `docs/deployment_monitoring_plan.md` | Myong Brian Pak |
| Coordinator (everyone) | `coordinator.py` routing and `SYSTEM_PROMPT`, `agent/loop.py` | all |

## [TEAM: name], [GitHub username]
What I built (files and tools by name):
What I decided (a charter or policy line I argued for, and why). Candidates from this build: noise 0.3 to 0.1 (`federation_policy.json` v1.1); the Harbor clause; the home-visit rule threshold of comorbidity index 4; the prohibited-use phrase list; the 0.90 threshold; the approver roles:
What I learned:
What I would do differently:

(Repeat for every member.)

## AI-use disclosure
An AI assistant (Claude) wrote the reference build of this repository, including code, tests, gold set and documents. A team submitting a version of it must replace this paragraph with its own disclosure of what an assistant did for the team, and every member must be able to explain every artifact.
