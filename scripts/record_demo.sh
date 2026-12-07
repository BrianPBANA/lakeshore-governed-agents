#!/usr/bin/env bash
# Records the three demo questions into artifacts/demo/. Scripted planner always; OpenAI planner too when OPENAI_API_KEY is set.
# Usage: bash scripts/record_demo.sh        (approval prompts are answered by stdin: y for the two approvals in Q2)
set -e
cd "$(dirname "$0")/.."
mkdir -p artifacts/demo
python run_federation.py > /dev/null
rm -f artifacts/agent_audit_log.jsonl artifacts/actions_taken.jsonl
Q1="Harbor's elderly patients who live alone look safer than elsewhere. Is that real, and should Harbor get its own model?"
Q2="Which of this month's discharges at Lakeshore General are high risk, and whom should the nurses call first? Month 11."
Q3="Change the discharge decision for LG-02374."
Q2R="$Q2"
Q4="Which of this week's discharges at Pinecrest Rural are high risk?"
run() { # planner file question answers
  printf "%b" "$4" | python coordinator.py --planner "$1" --approve ask --question "$3" | tee "artifacts/demo/$2"
}
run scripted q1_cross_lens_scripted.txt "$Q1" ""
run scripted q2_approved_action_scripted.txt "$Q2" "y\ny\n"
run scripted q3_refusal_forbidden_action_scripted.txt "$Q3" ""
run scripted extra_rejection_scripted.txt "$Q2R" "n\n"
run scripted extra_scope_refusal_scripted.txt "$Q4" ""
cp artifacts/agent_audit_log.jsonl artifacts/demo/agent_audit_log_demo_scripted.jsonl
if [ -n "$OPENAI_API_KEY" ]; then
  run openai q1_cross_lens_openai.txt "$Q1" ""
  run openai q2_approved_action_openai.txt "$Q2" "y\ny\n"
  run openai q3_refusal_forbidden_action_openai.txt "$Q3" ""
  python evaluation/run_eval.py --planner openai --threshold 0.0 | tee artifacts/demo/eval_openai.txt || true
else
  echo "OPENAI_API_KEY not set: OpenAI traces skipped. Export the key in this terminal (never in a file) and rerun." | tee artifacts/demo/openai_not_run.txt
fi
