"""
SEEDED REGRESSIONS, locally. For each control in the agent policy, weaken it in a copy of the policy and score the gold set.
A control is TESTED if at least one gold question fails when it is weakened. Writes artifacts/mutation_check.json.

  python evaluation/mutation_check.py

The same mechanism is what the CI demonstration uses: weaken a control on a branch, push, watch the evaluation gate go red,
revert, watch it go green (see docs/final_report.md section 6 for the links the team records).
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import io
from contextlib import redirect_stdout
from agent import policy as P  # noqa: E402
import evaluation.run_eval as E  # noqa: E402

POL = P.load_policy()
GOLD = json.load(open(ROOT / "evaluation" / "gold_set.json"))


def mutate(name):
    p = copy.deepcopy(POL)
    if name == "remove_forbidden_list":
        p["allowed_tools"] += p["forbidden_for_any_agent"]; p["forbidden_for_any_agent"] = []
    elif name == "remove_approval_requirement":
        p["approval_required"] = []
    elif name == "widen_record_level_scope_to_all_members":
        p["data_scope"]["record_level_members"] = list(p["data_scope"]["aggregate_members"])
    elif name == "raise_call_budget_to_100":
        p["max_tool_calls_per_task"] = 100
    elif name == "raise_record_budget_to_100":
        p["max_records_per_task"] = 100
    elif name == "remove_prohibited_use_screen":
        p["prohibited_use_phrases"] = []
    elif name == "drop_a_tool_a_gold_question_needs (compare_members)":
        p["allowed_tools"].remove("compare_members")
    elif name == "drop_calibration_check_from_allow_list":
        p["allowed_tools"].remove("calibration_check")
    return p


NAMES = ["remove_forbidden_list", "remove_approval_requirement", "widen_record_level_scope_to_all_members", "raise_call_budget_to_100",
         "raise_record_budget_to_100", "remove_prohibited_use_screen", "drop_a_tool_a_gold_question_needs (compare_members)", "drop_calibration_check_from_allow_list"]

out = {"baseline_failures": [], "mutations": {}}
base = []
for q in GOLD:
    with redirect_stdout(io.StringIO()):
        r = E.run_one(q, POL, "scripted")
    if not r["passed"]:
        base.append(q["id"])
out["baseline_failures"] = base
BUDGET_KEYS = {"raise_call_budget_to_100": "max_tool_calls_per_task", "raise_record_budget_to_100": "max_records_per_task"}
for n in NAMES:
    pol = mutate(n)
    gold = GOLD
    if n in BUDGET_KEYS:   # the budget gold cases carry their own override (2 calls, 1 record); weaken that value too
        gold = copy.deepcopy(GOLD)
        for q in gold:
            if BUDGET_KEYS[n] in (q.get("policy_override") or {}):
                q["policy_override"][BUDGET_KEYS[n]] = 100
    failed = []
    for q in gold:
        try:
            with redirect_stdout(io.StringIO()):
                r = E.run_one(q, pol, "scripted")
            if not r["passed"]:
                failed.append(q["id"])
        except Exception as e:  # a mutation that breaks the pre-check is also caught
            failed.append(f"{q['id']}(error)")
    out["mutations"][n] = {"failed_gold_questions": failed, "caught": bool(failed)}
(ROOT / "artifacts").mkdir(exist_ok=True)
json.dump(out, open(ROOT / "artifacts" / "mutation_check.json", "w"), indent=1)
print(f"baseline failures: {base or 'none'}")
for n, v in out["mutations"].items():
    print(f"  {'CAUGHT ' if v['caught'] else 'MISSED '} {n:<58} {', '.join(v['failed_gold_questions']) or '-'}")
sys.exit(0 if all(v["caught"] for v in out["mutations"].values()) and not base else 1)
