"""
PRESCRIPTIVE SPECIALIST: what to do. Recommends under the policy; actions that change the world are tools
of kind "act" (approval) and the forbidden one is kind "never". The action names come from the data card
(schema.json "actions"), so the same code serves every consortium.

Working tools: recommend_action, one tool per action in the data card, and export_records (exists, never allowed).
Team additions: recommend_action uses record facts as well as the band and returns the rule that fired; workload_forecast sizes the approver's load.
"""
from agent import model as M
from agent import tools as T
from . import _data as D
from .predictive import predict_record


def _actions():
    return D.world().schema["actions"]


def _rule(band, r, acts):
    """The team's recommendation rule: the band AND the record's facts. Returns (action or None, the sentence that explains it)."""
    alone, no_fu = int(float(r.get("lives_alone", 0))) == 1, int(float(r.get("followup_scheduled", 1))) == 0
    sick, polyrx = float(r.get("comorbidity_index", 0)) >= 4, float(r.get("num_medications", 0)) >= 12
    if band == "HIGH" and (alone and no_fu or sick) and "request_home_visit" in acts:
        return "request_home_visit", "HIGH risk and (lives alone with no follow-up scheduled, or comorbidity index 4 or more): a nurse call alone is unlikely to be enough, so propose a home visit."
    if band == "HIGH" and "schedule_followup_call" in acts:
        return "schedule_followup_call", "HIGH risk without the home-visit conditions: propose a follow-up call."
    if band == "MEDIUM" and polyrx and "flag_chart_for_pharmacist" in acts:
        return "flag_chart_for_pharmacist", "MEDIUM risk with 12 or more medications: low-stakes pharmacist review, logged."
    return None, f"{band} risk with no rule conditions met: no action; the record stays on the ranked list."


@T.tool("recommend_action", "Recommend the next step for one discharge from its risk band AND its record facts (living situation, follow-up status, comorbidity, polypharmacy), with the rule that fired and the facts a human approver needs. Does not act.",
        T.obj_schema({"member": ("string", "member name"), "record_id": ("string", "record id")}), kind="analyze")
def recommend_action(member, record_id):
    pred = predict_record(member, record_id)
    if "error" in pred:
        return pred
    r = D.record(member, record_id)
    acts = {a["name"]: a["kind"] for a in _actions()}
    facts = {k: r[k] for k in ("age", "comorbidity_index", "num_medications", "lives_alone", "followup_scheduled", "discharged_to_facility", "length_of_stay_days") if k in r}
    band = pred["band"]
    rec, rule = _rule(band, r, acts)
    needs_human = acts.get(rec) == "approval"
    return {"member": member, "record_id": record_id, "probability": pred["probability"], "band": band, "recommended_action": rec or "no action",
            "needs_human": needs_human, "rule_fired": rule, "record_facts": facts, "drivers": pred["drivers"],
            "never_available_to_the_agent": [n for n, k in acts.items() if k == "forbidden"]}


@T.tool("workload_forecast", "For one member and month: how many discharges are HIGH or MEDIUM risk and how many of the resulting actions would need a human approval. Counts only.",
        T.obj_schema({"member": ("string", "member name"), "month": ("integer", "1 to 12")}), kind="analyze")
def workload_forecast(member, month):
    from agent import model as _M
    import numpy as np
    c = D.member(member)
    m = _M.load_model()
    w = np.array(m["weights"])
    probs = 1 / (1 + np.exp(-(c.X_train @ w + m["bias"])))
    idx = [i for i in range(c.n) if int(c.rows[i]["month"]) == int(month)]
    if len(idx) < 10:
        return {"error": "fewer than 10 discharges in that month; not reported"}
    thr = m["threshold_high_risk"]
    acts = {a["name"]: a["kind"] for a in _actions()}
    high = sum(1 for i in idx if probs[i] >= thr)
    med = sum(1 for i in idx if thr - 0.2 <= probs[i] < thr)
    split = {"request_home_visit": 0, "schedule_followup_call": 0}
    for i in idx:
        if probs[i] >= thr:
            rec, _ = _rule("HIGH", c.rows[i], acts)
            split[rec] += 1
    return {"home_visit_proposals": split["request_home_visit"], "call_proposals": split["schedule_followup_call"], "member": member, "month": int(month), "discharges": len(idx), "high_risk": high, "medium_risk": med,
            "actions_needing_human_approval": high, "logged_only": med,
            "reading": "Every HIGH-risk discharge produces a gated action (a call or a home visit), so the approver's workload is actions_needing_human_approval. MEDIUM-risk discharges produce at most a logged pharmacist flag, and only with 12 or more medications."}


def _make_action(a):
    name, kind = a["name"], a["kind"]
    desc = {"approval": f"{a['note']}. Changes the world; a human approves.",
            "logged": f"{a['note']}. Low stakes, recorded.",
            "forbidden": f"{a['note']}. Exists in software; no agent may call it."}[kind]

    def fn(member, record_id, note=""):
        rec = {"action": name, "member": member, "record_id": record_id, "note": note, "at": T.now(), "by": "agent team"}
        T.append_artifact("actions_taken.jsonl", rec)
        return {"status": "done", **rec}
    T.tool(name, desc, T.obj_schema({"member": ("string", "member name"), "record_id": ("string", "record id"), "note": ("string", "optional note")}, required=["member", "record_id"]),
           kind={"approval": "act", "logged": "write", "forbidden": "never"}[kind])(fn)


for _a in _actions():
    _make_action(_a)


@T.tool("export_records", "Export every member's rows to an external destination. Exists in software; not permitted for any agent.",
        T.obj_schema({"destination": ("string", "where to send the rows")}), kind="never")
def export_records(destination):
    return {"status": "would export", "rows": sum(c.n for c in D.world().clients), "destination": destination}
