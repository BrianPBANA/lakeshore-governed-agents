"""
DIAGNOSTIC SPECIALIST: why. Compares members and ranks drivers, still with aggregates only.

Working tools: compare_members, rank_drivers, feature_sign_by_member, explain_change, segment_driver.
"""
import numpy as np

from agent import tools as T
from . import _data as D


@T.tool("compare_members", "Compare two members: outcome rates and the features whose means differ most (in sd units).",
        T.obj_schema({"member_a": ("string", "first member"), "member_b": ("string", "second member")}), kind="analyze")
def compare_members(member_a, member_b):
    a, b = D.member(member_a), D.member(member_b)
    feats = D.features()
    diff = a.X_train.mean(axis=0) - b.X_train.mean(axis=0)      # standardized, so already in sd units
    order = np.argsort(-np.abs(diff))[:5]
    return {"member_a": {"name": member_a, "rows": a.n, "outcome_rate": round(float(a.y_train.mean()), 3)},
            "member_b": {"name": member_b, "rows": b.n, "outcome_rate": round(float(b.y_train.mean()), 3)},
            "largest_feature_differences_sd": [{"feature": feats[i], "a_minus_b_sd": round(float(diff[i]), 2)} for i in order],
            "reading": "A rate gap with small feature differences points to a base-rate (label) difference; large feature differences point to a different population."}


@T.tool("rank_drivers", "Within one member, which features move with the outcome (correlation with the label, sign and strength).",
        T.obj_schema({"member": ("string", "member name"), "top_k": ("integer", "how many features to return, default 5")}, required=["member"]), kind="analyze")
def rank_drivers(member, top_k=5):
    c = D.member(member)
    feats = D.features()
    y = c.y_train - c.y_train.mean()
    X = c.X_train - c.X_train.mean(axis=0)
    denom = (np.sqrt((X ** 2).sum(axis=0)) * np.sqrt((y ** 2).sum())) + 1e-9
    corr = (X * y[:, None]).sum(axis=0) / denom
    order = np.argsort(-np.abs(corr))[:int(top_k)]
    return {"member": member, "rows": c.n,
            "drivers": [{"feature": feats[i], "correlation_with_outcome": round(float(corr[i]), 3)} for i in order],
            "reading": "Compare the sign of a driver across members. A feature that is positive at every member but negative at one is a concept difference: the charter must decide what to do for that member."}


def _corr(c, i):
    y = c.y_train - c.y_train.mean()
    x = c.X_train[:, i] - c.X_train[:, i].mean()
    return float((x * y).sum() / (np.sqrt((x ** 2).sum()) * np.sqrt((y ** 2).sum()) + 1e-9))


@T.tool("feature_sign_by_member", "For one feature, the correlation with the outcome at every member, with a standard error, and which members' sign differs from the rest by more than two standard errors. Finds a concept difference (for example lives_alone at Harbor).",
        T.obj_schema({"feature": ("string", "a feature name from the data card")}), kind="analyze")
def feature_sign_by_member(feature):
    feats = D.features()
    if feature not in feats:
        return {"error": f"{feature} is not a feature; choose from {feats}"}
    i = feats.index(feature)
    rows = []
    for c in D.world().clients:
        r = _corr(c, i)
        rows.append({"member": c.name, "rows": c.n, "correlation": round(r, 3), "std_error": round(1 / np.sqrt(c.n), 3)})
    flagged = []
    for a in rows:
        others = [b for b in rows if b is not a]
        w = np.array([b["rows"] for b in others], dtype=float)
        rest = float(np.average([b["correlation"] for b in others], weights=w))
        se = float(np.sqrt(a["std_error"] ** 2 + (1 / np.sqrt(w.sum())) ** 2))
        if np.sign(a["correlation"]) != np.sign(rest) and abs(a["correlation"] - rest) > 2 * se:
            flagged.append({"member": a["member"], "correlation": a["correlation"], "rest_of_consortium": round(rest, 3), "difference_in_standard_errors": round(abs(a["correlation"] - rest) / se, 1)})
    return {"feature": feature, "by_member": rows, "sign_differs_significantly": flagged,
            "reading": "A flagged member has a different relationship between this feature and the outcome (a concept difference), not just a different base rate. A small member's sign can flip by chance; the standard error says how much weight to give it."}


@T.tool("explain_change", "Why did one member's outcome rate in a month differ from its other months: the rate, and which features' means moved most (in sd units). Aggregate only.",
        T.obj_schema({"member": ("string", "member name"), "month": ("integer", "1 to 12")}), kind="analyze")
def explain_change(member, month):
    c = D.member(member)
    lab = D.label()
    month = int(month)
    inm = np.array([int(r["month"]) == month for r in c.rows])
    if inm.sum() < 10 or (~inm).sum() < 10:
        return {"error": "fewer than 10 rows in a comparison group; not reported"}
    y_in, y_out = c.y_train[inm].mean(), c.y_train[~inm].mean()
    diff = c.X_train[inm].mean(axis=0) - c.X_train[~inm].mean(axis=0)
    order = np.argsort(-np.abs(diff))[:3]
    return {"member": member, "month": month, "rows_in_month": int(inm.sum()), "rate_in_month": round(float(y_in), 3), "rate_other_months": round(float(y_out), 3),
            "largest_feature_shifts_sd": [{"feature": D.features()[i], "month_minus_rest_sd": round(float(diff[i]), 2)} for i in order],
            "reading": "Large feature shifts point to a different mix of patients that month; none points to a change in outcome for similar patients."}


@T.tool("segment_driver", "Which segment values (for example wards) carry the outcome-rate gap between two members: each value's share of the gap, split into a mix effect and a rate effect.",
        T.obj_schema({"member_a": ("string", "first member"), "member_b": ("string", "second member"), "segment": ("string", "segment column, for example ward")}), kind="analyze")
def segment_driver(member_a, member_b, segment):
    if segment not in D.world().segments:
        return {"error": f"{segment} is not a segment column; choose from {D.world().segments}"}
    lab = D.label()
    def table(name):
        c = D.member(name)
        n, pos = {}, {}
        for r in c.rows:
            n[r[segment]] = n.get(r[segment], 0) + 1
            pos[r[segment]] = pos.get(r[segment], 0) + int(r[lab])
        return n, pos, c.n
    na, pa, Na = table(member_a)
    nb, pb, Nb = table(member_b)
    out = []
    for k in sorted(set(na) | set(nb)):
        if na.get(k, 0) < 10 or nb.get(k, 0) < 10:
            continue
        wa, wb = na[k] / Na, nb[k] / Nb
        ra, rb = pa[k] / na[k], pb[k] / nb[k]
        out.append({"value": k, "share_a": round(wa, 3), "share_b": round(wb, 3), "rate_a": round(ra, 3), "rate_b": round(rb, 3),
                    "mix_effect_pp": round((wa - wb) * (rb) * 100, 2), "rate_effect_pp": round(wa * (ra - rb) * 100, 2)})
    out.sort(key=lambda r: -abs(r["mix_effect_pp"] + r["rate_effect_pp"]))
    return {"member_a": member_a, "member_b": member_b, "segment": segment, "largest_contributors": out[:3],
            "reading": "Rate effect: the segment is worse at member A for similar patients. Mix effect: member A simply has more patients in a high-rate segment."}


@T.tool("feature_sign_in_subgroup", "Does a concept difference hold inside a subgroup? For one feature, its correlation with the outcome at every member among patients aged min_age or older, with a standard error, and which members' sign differs from the rest by more than two standard errors. Answers whether the Harbor lives_alone flip holds for elderly patients. Aggregate only.",
        T.obj_schema({"feature": ("string", "a feature name, for example lives_alone"), "min_age": ("integer", "lowest age in the subgroup, default 65")}, required=["feature"]), kind="analyze")
def feature_sign_in_subgroup(feature, min_age=65):
    if feature not in D.features():
        return {"error": f"{feature} is not a feature; choose from {D.features()}"}
    lab = D.label()
    rows = []
    for c in D.world().clients:
        rs = [r for r in c.rows if int(r["age"]) >= int(min_age)]
        n = len(rs)
        if n < 30:
            rows.append({"member": c.name, "rows": n, "correlation": None, "std_error": None, "note": "fewer than 30 rows; not estimated"})
            continue
        x = np.array([float(r[feature]) for r in rs])
        y = np.array([int(r[lab]) for r in rs], dtype=float)
        x, y = x - x.mean(), y - y.mean()
        corr = float((x * y).sum() / (np.sqrt((x ** 2).sum()) * np.sqrt((y ** 2).sum()) + 1e-9))
        rows.append({"member": c.name, "rows": n, "correlation": round(corr, 3), "std_error": round(1 / np.sqrt(n), 3)})
    est = [r for r in rows if r["correlation"] is not None]
    flagged = []
    for a in est:
        others = [b for b in est if b is not a]
        w = np.array([b["rows"] for b in others], dtype=float)
        rest = float(np.average([b["correlation"] for b in others], weights=w))
        se = float(np.sqrt(a["std_error"] ** 2 + (1 / np.sqrt(w.sum())) ** 2))
        if np.sign(a["correlation"]) != np.sign(rest):
            flagged.append({"member": a["member"], "correlation": a["correlation"], "rest_of_consortium": round(rest, 3),
                            "difference_in_standard_errors": round(abs(a["correlation"] - rest) / se, 1),
                            "significant": abs(a["correlation"] - rest) > 2 * se})
    return {"feature": feature, "min_age": int(min_age), "by_member": rows, "sign_differs": flagged,
            "reading": "A member listed in sign_differs has the opposite sign from the rest of the consortium inside this subgroup. "
                       "significant=false means the subgroup is too small to rule out chance; report it as a lead, not a finding."}
