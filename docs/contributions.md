# Individual contribution statements

**This file is a scaffold, not the statements.** The reference build was written by one author, so it cannot claim any person's work. Each team member writes their own paragraph from the four prompts below. Claim what `git log --author="<you>"` shows; the grader reads the two side by side.

## Roles (one owner per specialist, one for governance and CI, everyone on the coordinator)
| Role | Files and tools it owns | Person |
|---|---|---|
| Federation owner | `governance/federation_policy.json`, `run_federation.py`, `experiments/run_experiments.py`, `docs/model_card.md`, `docs/privacy_analysis.md` | Myong Brian Pak |
| Descriptive owner | `specialists/descriptive.py` (`compare_month_over_month`, `top_segments_consortium_wide`) | Abdul Rahman Mohammed (rahmanabdulmohammed3) |
| Diagnostic owner | `specialists/diagnostic.py` (`feature_sign_by_member`, `explain_change`, `segment_driver`) | Sharon Das |
| Predictive owner | `specialists/predictive.py` (`calibration_check`, `what_if`) | Sharon Das |
| Prescriptive owner | `specialists/prescriptive.py` (`recommend_action` rule, `workload_forecast`), `docs/approval_design.md` | Abdul Rahman Mohammed (rahmanabdulmohammed3) |
| Governance and CI owner | `governance/agent_policy.json`, `evaluation/`, `.github/workflows/ci.yml`, `docs/risk_register.md`, `docs/agent_card.md`, `docs/deployment_monitoring_plan.md` | Myong Brian Pak |
| Coordinator (everyone) | `coordinator.py` routing and `SYSTEM_PROMPT`, `agent/loop.py` | all |

## [TEAM: name], [GitHub username]
What I built (files and tools by name):
What I decided (a charter or policy line I argued for, and why). Candidates from this build: noise 0.3 to 0.1 (`federation_policy.json` v1.1); the Harbor clause; the home-visit rule threshold of comorbidity index 4; the prohibited-use phrase list; the 0.90 threshold; the approver roles:
What I learned:
What I would do differently:

What I built (files and tools by name): I created the team repository from the template and set up the collaborators and the CI workflow check (.github/workflows/ci.yml). I brought the project build into the repo and ran python run_federation.py --baselines, python -m pytest -q tests/ and python evaluation/run_eval.py to confirm the gate passes, 47 tests pass and the gold set scores 27 of 27. I made the seeded-regression branch that produced the red Actions run by removing compare_members from allowed_tools in governance/agent_policy.json. I edited docs/final_report.md (the red and green run links and the OpenAI planner status), docs/agent_card.md (the OpenAI planner row) and filled in the owners in governance/agent_policy.json, governance/federation_policy.json, docs/privacy_analysis.md and the roles table in this file. Most of the code in specialists/, coordinator.py, agent/ and evaluation/ was written by an AI assistant, not by me.

What I decided: I decided we would present with the scripted planner because the team had no OpenAI key, and to say so in docs/agent_card.md and docs/final_report.md instead of leaving that row empty. I chose compare_members as the control to break, because removing it made four gold questions fail and dropped the pass rate to 0.85 against the 0.90 threshold, which is the red run.

What I learned: A control you cannot show failing is only a belief. Removing one tool turned the gate red, and that is what proves the gate works. The policy sits around the planner, so the planner can change without the rules changing.

What I would do differently: Ask for an OpenAI key at the start so we could test the planner on a real model. I would also check the repo name in the address bar before editing, because I opened the template fork twice by mistake.


(Repeat for every member.)

## AI-use disclosure
An AI assistant (Claude) wrote the reference build of this repository, including code, tests, gold set and documents. A team submitting a version of it must replace this paragraph with its own disclosure of what an assistant did for the team, and every member must be able to explain every artifact.
