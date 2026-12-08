"""
PREDICTIVE SPECIALIST: what will happen. The federated model as a tool, with its card facts attached.

Working tools: model_card_facts, predict_record, rank_records_by_risk, calibration_check, what_if.
"""
import numpy as np

from agent import model as M
from agent import tools as T
from . import _data as D


def _m():
    return M.load_model()


@T.tool("model_card_facts", "Provenance of the federated model: members, charter, gate decision, accuracy overall and per member, prohibited uses.",
        T.obj_schema({}), kind="read")
def model_card_facts():
    m = _m()
    return {k: m[k] for k in ("model_name", "charter", "gate_decision", "neutral_test_accuracy", "per_member_accuracy", "intended_use", "prohibited_uses", "threshold_high_risk")}


@T.tool("predict_record", "Probability of the outcome for ONE record of a member, with band and top drivers. Record-level: scope applies.",
        T.obj_schema({"member": ("string", "the member that holds the record"), "record_id": ("string", "the record's id, for example LG-00042")}), kind="model")
def predict_record(member, record_id):
    r = D.record(member, record_id)
    if r is None:
        return {"error": f"no record {record_id} at {member}"}
    m = _m()
    p = M.score(r, m)
    return {"member": member, "record_id": record_id, "probability": round(p, 3), "band": M.band(p, m["threshold_high_risk"]),
            "threshold": m["threshold_high_risk"], "drivers": M.top_drivers(r, m), "model": m["model_name"],
            "model_neutral_test_accuracy": m["neutral_test_accuracy"]}


@T.tool("rank_records_by_risk", "The top_k highest-risk records of a member, optionally restricted to one month. Record-level: scope applies.",
        T.obj_schema({"member": ("string", "member name"), "top_k": ("integer", "how many records, default 5"), "month": ("integer", "1 to 12, optional")}, required=["member"]), kind="model")
def rank_records_by_risk(member, top_k=5, month=None):
    c = D.member(member)
    m = _m()
    w = np.array(m["weights"])
    probs = 1 / (1 + np.exp(-(c.X_train @ w + m["bias"])))
    idx = [i for i in range(c.n) if month is None or int(c.rows[i]["month"]) == int(month)]
    idx.sort(key=lambda i: -probs[i])
    top = idx[:int(top_k)]
    return {"member": member, "month": month, "considered": len(idx),
            "records": [{"record_id": c.ids[i], "probability": round(float(probs[i]), 3), "band": M.band(float(probs[i]), m["threshold_high_risk"])} for i in top],
            "high_risk_share": round(float((probs[idx] >= m["threshold_high_risk"]).mean()), 3) if idx else None}


@T.tool("calibration_check", "Predicted versus actual outcome rate for one member's rows of the neutral evaluation set, optionally split by a binary feature (for example lives_alone). Shows where the federated model is miscalibrated for a member.",
        T.obj_schema({"member": ("string", "member name"), "feature": ("string", "optional binary feature to split on")}, required=["member"]), kind="analyze")
def calibration_check(member, feature=None):
    w = D.world()
    names = [c.name for c in w.clients]
    if member not in names:
        return {"error": f"no member {member}"}
    X, y = w.test_for(names.index(member))
    m = _m()
    probs = 1 / (1 + np.exp(-(X @ np.array(m["weights"]) + m["bias"])))
    def block(mask):
        n = int(mask.sum())
        if n < 10:
            return {"rows": n, "note": "suppressed (fewer than 10 rows)"}
        return {"rows": n, "predicted_rate": round(float(probs[mask].mean()), 3), "actual_rate": round(float(y[mask].mean()), 3),
                "gap_pp": round(float((probs[mask].mean() - y[mask].mean()) * 100), 1)}
    out = {"member": member, "all": block(np.ones(len(y), dtype=bool))}
    if feature:
        if feature not in m["features"]:
            return {"error": f"{feature} is not a feature"}
        j = m["features"].index(feature)
        mu, sd = m["human_units_mean_sd"][feature]
        raw = X[:, j] * sd + mu
        out["split_on"] = feature
        out[f"{feature}=1"] = block(raw > (mu if sd == 0 else 0.5))
        out[f"{feature}=0"] = block(raw <= 0.5)
    out["reading"] = "A positive gap means the model over-predicts for this group; a member or subgroup with a large gap is a candidate for fine-tuning or a charter clause."
    return out


@T.tool("what_if", "Change one feature of ONE record and see how the probability moves (for example followup_scheduled 0 to 1). Record-level: scope applies. Does not change the record.",
        T.obj_schema({"member": ("string", "member that holds the record"), "record_id": ("string", "record id"), "feature": ("string", "feature to change"), "value": ("number", "new value in human units")}), kind="model")
def what_if(member, record_id, feature, value):
    r = D.record(member, record_id)
    if r is None:
        return {"error": f"no record {record_id} at {member}"}
    m = _m()
    if feature not in m["features"]:
        return {"error": f"{feature} is not a feature"}
    before = M.score(r, m)
    r2 = dict(r)
    r2[feature] = value
    after = M.score(r2, m)
    return {"member": member, "record_id": record_id, "feature": feature, "from": r[feature], "to": value,
            "probability_before": round(before, 3), "probability_after": round(after, 3), "change_pp": round((after - before) * 100, 1),
            "note": "Model-based what-if, not a causal estimate."}


@T.tool("calibration_in_subgroup", "Is the federated model calibrated for an age subgroup of one member, split by a 0/1 feature? Predicted versus actual rate on the member's neutral evaluation rows aged min_age or older, for feature=1 and feature=0, and whether the model ranks the two groups in the wrong order. Aggregate only; cells under 10 rows are suppressed.",
        T.obj_schema({"member": ("string", "member name"), "feature": ("string", "a 0/1 feature, for example lives_alone"), "min_age": ("integer", "lowest age in the subgroup, default 65")}, required=["member", "feature"]), kind="analyze")
def calibration_in_subgroup(member, feature, min_age=65):
    w = D.world()
    names = [c.name for c in w.clients]
    if member not in names:
        return {"error": f"no member {member}"}
    m = _m()
    if feature not in m["features"]:
        return {"error": f"{feature} is not a feature"}
    X, y = w.test_for(names.index(member))
    probs = 1 / (1 + np.exp(-(X @ np.array(m["weights"]) + m["bias"])))
    def raw(f):
        mu, sd = m["human_units_mean_sd"][f]
        return X[:, m["features"].index(f)] * sd + mu
    old = raw("age") >= int(min_age)
    flag = raw(feature) > 0.5
    groups = {}
    for name, mask in ((f"{feature}=1", old & flag), (f"{feature}=0", old & ~flag)):
        n = int(mask.sum())
        groups[name] = ({"rows": n, "note": "suppressed (fewer than 10 rows)"} if n < 10 else
                        {"rows": n, "predicted_rate": round(float(probs[mask].mean()), 3), "actual_rate": round(float(y[mask].mean()), 3),
                         "gap_pp": round(float((probs[mask].mean() - y[mask].mean()) * 100), 1)})
    a, b = groups[f"{feature}=1"], groups[f"{feature}=0"]
    reversed_order = ("predicted_rate" in a and "predicted_rate" in b and
                      (a["predicted_rate"] - b["predicted_rate"]) * (a["actual_rate"] - b["actual_rate"]) < 0)
    return {"member": member, "feature": feature, "min_age": int(min_age), "groups": groups, "ranking_reversed": bool(reversed_order),
            "reading": "ranking_reversed=true means the model puts the lower-risk group above the higher-risk one, so follow-up chosen by the model "
                       "would go to the wrong group first. Evidence for the member's charter clause (fine-tune or drop the feature there)."}
