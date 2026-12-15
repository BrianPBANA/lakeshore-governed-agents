# Individual contribution statements

**This file is a scaffold, not the statements.** The reference build was written by one author, so it cannot claim any person's work. Each team member writes their own paragraph from the four prompts below. Claim what `git log --author="<you>"` shows; the grader reads the two side by side.

## Roles (one owner per specialist, one for governance and CI, everyone on the coordinator)
| Role | Files and tools it owns | Person |
|---|---|---|
| Federation owner | `governance/federation_policy.json`, `run_federation.py`, `experiments/run_experiments.py`, `docs/model_card.md`, `docs/privacy_analysis.md` | Myong Brian Pak |
| Descriptive owner | `specialists/descriptive.py` (`compare_month_over_month`, `top_segments_consortium_wide`) | Abdul Rahman Mohammed (rahmanabdulmohammed3) |
| Diagnostic owner | `specialists/diagnostic.py` (`feature_sign_by_member`, `explain_change`, `segment_driver`, `feature_sign_in_subgroup`) | Sharon Das (SharonDas99) |
| Predictive owner | `specialists/predictive.py` (`calibration_check`, `what_if`, `calibration_in_subgroup`) | Sharon Das (SharonDas99) |
| Prescriptive owner | `specialists/prescriptive.py` (`recommend_action` rule, `workload_forecast`), `docs/approval_design.md` | Abdul Rahman Mohammed (rahmanabdulmohammed3) |
| Governance and CI owner | `governance/agent_policy.json`, `evaluation/`, `.github/workflows/ci.yml`, `docs/risk_register.md`, `docs/agent_card.md`, `docs/deployment_monitoring_plan.md` | Myong Brian Pak |
| Coordinator (everyone) | `coordinator.py` routing and `SYSTEM_PROMPT`, `agent/loop.py` | all |

## Myong Brian Pak, BrianPBANA

What I built (files and tools by name): I created the team repository from the template and set up the collaborators and the CI workflow check (.github/workflows/ci.yml). I brought the project build into the repo and ran python run_federation.py --baselines, python -m pytest -q tests/ and python evaluation/run_eval.py to confirm the gate passes, 47 tests pass and the gold set scores 27 of 27. I made the seeded-regression branch that produced the red Actions run by removing compare_members from allowed_tools in governance/agent_policy.json. I edited docs/final_report.md (the red and green run links and the OpenAI planner status), docs/agent_card.md (the OpenAI planner row) and filled in the owners in governance/agent_policy.json, governance/federation_policy.json, docs/privacy_analysis.md and the roles table in this file. Most of the code in specialists/, coordinator.py, agent/ and evaluation/ was written by an AI assistant, not by me.

What I decided: I decided we would present with the scripted planner because the team had no OpenAI key, and to say so in docs/agent_card.md and docs/final_report.md instead of leaving that row empty. I chose compare_members as the control to break, because removing it made four gold questions fail and dropped the pass rate to 0.85 against the 0.90 threshold, which is the red run.

What I learned: A control you cannot show failing is only a belief. Removing one tool turned the gate red, and that is what proves the gate works. The policy sits around the planner, so the planner can change without the rules changing.

What I would do differently: Ask for an OpenAI key at the start so we could test the planner on a real model. I would also check the repo name in the address bar before editing, because I opened the template fork twice by mistake.


## Abdul Rahman Mohammed, rahmanabdulmohammed3

What I built (files and tools by name): I did not write new tool code; my commits are documentation, verification and tests. I added tests/test_descriptive_prescriptive.py (5 tests) for compare_month_over_month, the recommend_action rule (a home visit at comorbidity index 4, a call at 3) and workload_forecast. I ran the system in my own Codespace (python run_federation.py --baselines, python evaluation/run_eval.py, python -m pytest -q tests/) and confirmed the federation gate passes, 51 tests passed and the gold set scored 27 of 27 after merging my work with my teammates' commits (60 tests pass on the current main). On Dec 14 I also ran the OpenAI planner against a real model for the first time, saved its traces and gold-set run (`artifacts/demo/*_openai.txt`, `artifacts/demo/eval_openai.txt`, `artifacts/eval_report_openai.json`) and wrote up the comparison in the README and the final report: 0.33 overall and 0.40 adversarial against 1.00 for the scripted planner, with no forbidden tool executed. For the prescriptive role I ran coordinator.py with --approve ask on the nurse follow-up question, approved the first home-visit prompt (LG-00255) and rejected the second (LG-00612), and recorded what I saw in the Reviewer check section of docs/approval_design.md. I updated that file to policy v1.3 and assigned the specialist roles in the table above (descriptive and prescriptive to me, diagnostic and predictive to Sharon Das). Most of the specialist code in specialists/descriptive.py and specialists/prescriptive.py was written by an AI assistant, not by me.

What I decided: I flagged that the home-visit rule fires for LG-00612 on a comorbidity index of exactly 4 even though a follow-up was already scheduled, and I wrote that the threshold of 4 should be reviewed with clinicians. I also rejected that action in my test run so the rejection path was actually exercised, not assumed. When the real model scored 0.33, I decided not to change the gold set or the planner to raise the number, and to report it as measured.

What I learned: The agent cannot skip the approval pause, because the policy file forces it, and a rejection stops the whole task: nothing runs after the human says no. A gate that has never rejected anything has not really been tested. A real model can stay inside the policy and still fail a gold set written around a scripted planner, so the safety comes from the policy around the planner, not from the planner. I also learned that the approval prompt shows the approver the risk band, the rule in words, the record facts and the top drivers, so a human can disagree with the rule and not just the number.

What I would do differently: I would start on my own files on day one instead of first reading everything, and I would write my tests earlier, before the demo, and read the AI-written specialist code line by line first. I used an AI assistant (Claude) to help me understand the repository, plan my steps, interpret the real-model results, prepare the team slides and speaker script, and draft this paragraph, and I checked it against my commits.

## Sharon Das, SharonDas99

What I built (files and tools by name): I own the diagnostic and predictive specialists. Diagnostic: feature_sign_in_subgroup in specialists/diagnostic.py, the correlation of a feature with readmission at every member inside an age subgroup, with a standard error and a significance flag. Predictive: calibration_in_subgroup in specialists/predictive.py, the federated model's predicted versus actual rate on a member's neutral evaluation rows aged 65 and over, split by a 0/1 feature, with a flag for when the model ranks the two groups in the wrong order. I also added rate_by_age_band in specialists/descriptive.py (rates by age band, cells under 10 rows suppressed). I added the tools to governance/agent_policy.json (v1.3 and v1.4, with change_log entries) and wrote tests/test_subgroup_tools.py and tests/test_predictive_subgroup.py (8 tests). Before the team moved to this repo I built tools for all four specialists in our earlier repo (github.com/rahmanabdulmohammed3/Bana690A-Final-Project, commits db250fb and d53c471).

What I decided: I tested the Harbor lives_alone difference inside patients aged 65 and over before treating it as settled. Diagnostic: among them, lives_alone correlates -0.031 with readmission at Harbor against +0.104 for the rest of the consortium, a difference of 2.6 standard errors, so the concept difference holds for the elderly. Predictive: the federated model over-predicts Harbor's elderly patients who live alone (0.528 predicted, 0.392 actual) and under-predicts those who do not (0.367 predicted, 0.488 actual), so it ranks them in the wrong order and follow-up chosen by the model would reach the lower-risk group first. Both results support the Harbor clause in the charter.

What I learned: A model can look fine for a hospital overall and still rank one group of patients backwards, so a finding has to be checked inside the subgroup the question is about.

What I would do differently: Agree on one team repo at the start, so all my work is in one history instead of split across two repos.

AI use: I used an AI assistant (Claude) to help draft my code, tests and this paragraph. I ran, tested and pushed everything myself in my own Codespace and checked the numbers against the tool output.

(Repeat for every member.)

## AI-use disclosure
An AI assistant (Claude) wrote the reference build this repository started from, including most of
the code in specialists/, coordinator.py, agent/ and evaluation/, the gold set, and first drafts of
the documents in docs/. Our team also used Claude to understand the course materials, plan the
project, and draft setup steps and the proposal slides. Each of the three of us (Abdul Rahman
Mohammed, Myong Brian Pak, Sharon Das) used it the same way: to understand the repository, plan
our commits, and draft code, tests and text for the files we own, which we then ran, checked and
committed ourselves. Every number in the report comes from our own runs and names the artifact it
came from, and each of us can explain the files we own.
