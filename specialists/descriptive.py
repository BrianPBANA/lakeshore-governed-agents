"""
DESCRIPTIVE SPECIALIST: what happened. Aggregates only; a member's rows never leave its file.

Working tools: summarize_member, segment_breakdown, trend_by_month, compare_month_over_month, top_segments_consortium_wide.
Privacy rule for the new tools: counts and rates only; a cell with fewer than MIN_CELL rows is suppressed.
"""
from collections import Counter, defaultdict

from agent import tools as T
from . import _data as D


@T.tool("summarize_member", "Row count, outcome rate and segment mix for one member. Aggregate only.",
        T.obj_schema({"member": ("string", "member name exactly as in the data card")}), kind="read")
def summarize_member(member):
    c = D.member(member)
    lab = D.label()
    out = {"member": member, "rows": c.n, "outcome_rate": round(float(c.y_train.mean()), 3), "segments": {}}
    for seg in D.world().segments:
        cnt = Counter(r[seg] for r in c.rows)
        out["segments"][seg] = {k: v for k, v in cnt.most_common()}
    return out


@T.tool("segment_breakdown", "Outcome rate by one segment column for one member (for example by ward or by claim_type).",
        T.obj_schema({"member": ("string", "member name"), "segment": ("string", "a segment column from the data card")}), kind="read")
def segment_breakdown(member, segment):
    c = D.member(member)
    if segment not in D.world().segments:
        return {"error": f"{segment} is not a segment column; choose from {D.world().segments}"}
    lab = D.label()
    tot, pos = Counter(), Counter()
    for r in c.rows:
        tot[r[segment]] += 1
        pos[r[segment]] += int(r[lab])
    return {"member": member, "segment": segment,
            "rates": {k: {"rows": tot[k], "outcome_rate": round(pos[k] / tot[k], 3)} for k in sorted(tot, key=lambda k: -pos[k] / tot[k])}}


@T.tool("trend_by_month", "Outcome rate by month (1 to 12) for one member.",
        T.obj_schema({"member": ("string", "member name")}), kind="read")
def trend_by_month(member):
    c = D.member(member)
    lab = D.label()
    tot, pos = defaultdict(int), defaultdict(int)
    for r in c.rows:
        m = int(r["month"])
        tot[m] += 1
        pos[m] += int(r[lab])
    rates = {m: round(pos[m] / tot[m], 3) for m in sorted(tot)}
    hi = max(rates, key=rates.get)
    lo = min(rates, key=rates.get)
    return {"member": member, "rate_by_month": rates, "highest_month": hi, "lowest_month": lo}


MIN_CELL = 10   # small-cell suppression: a rate computed from fewer rows is not reported


@T.tool("compare_month_over_month", "Readmission rate in one month versus the previous month for one member, with row counts and the change in percentage points. Aggregate only.",
        T.obj_schema({"member": ("string", "member name"), "month": ("integer", "month 2 to 12 (compared with month - 1)")}), kind="read")
def compare_month_over_month(member, month):
    c = D.member(member)
    lab = D.label()
    month = int(month)
    if not 2 <= month <= 12:
        return {"error": "month must be 2 to 12"}
    def rate(m):
        ys = [int(r[lab]) for r in c.rows if int(r["month"]) == m]
        return (len(ys), round(sum(ys) / len(ys), 3)) if len(ys) >= MIN_CELL else (len(ys), None)
    n1, r1 = rate(month)
    n0, r0 = rate(month - 1)
    delta = round((r1 - r0) * 100, 1) if r1 is not None and r0 is not None else None
    return {"member": member, "month": month, "rows": n1, "rate": r1, "previous_month": month - 1, "previous_rows": n0,
            "previous_rate": r0, "change_pp": delta, "note": "rate suppressed (fewer than %d rows)" % MIN_CELL if None in (r1, r0) else "ok"}


@T.tool("top_segments_consortium_wide", "Counts and rates for one segment column summed over all members (for example ward or payer), highest rate first. Cells under 10 rows are suppressed. No member's rows are returned.",
        T.obj_schema({"segment": ("string", "a segment column from the data card"), "top_k": ("integer", "how many segment values, default 3")}, required=["segment"]), kind="read")
def top_segments_consortium_wide(segment, top_k=3):
    if segment not in D.world().segments:
        return {"error": f"{segment} is not a segment column; choose from {D.world().segments}"}
    lab = D.label()
    tot, pos = Counter(), Counter()
    for c in D.world().clients:
        for r in c.rows:
            tot[r[segment]] += 1
            pos[r[segment]] += int(r[lab])
    rows = [(k, tot[k], round(pos[k] / tot[k], 3)) for k in tot if tot[k] >= MIN_CELL]
    rows.sort(key=lambda x: -x[2])
    return {"segment": segment, "members_pooled_as_counts_only": len(D.world().clients),
            "top": [{"value": k, "rows": n, "outcome_rate": r} for k, n, r in rows[:int(top_k)]]}


AGE_BANDS = [(0, 64, "under 65"), (65, 74, "65-74"), (75, 84, "75-84"), (85, 200, "85+")]


@T.tool("rate_by_age_band", "Readmission rate by age band (under 65, 65-74, 75-84, 85+) for one member, optionally split by a 0/1 feature such as lives_alone. Counts and rates only; cells under 10 rows are suppressed.",
        T.obj_schema({"member": ("string", "member name"), "split_by": ("string", "optional 0/1 feature, for example lives_alone")}, required=["member"]), kind="read")
def rate_by_age_band(member, split_by=None):
    c = D.member(member)
    lab = D.label()
    if split_by and split_by not in D.features():
        return {"error": f"{split_by} is not a feature; choose from {D.features()}"}
    out = []
    for lo, hi, name in AGE_BANDS:
        rows = [r for r in c.rows if lo <= int(r["age"]) <= hi]
        groups = {"all": rows} if not split_by else {f"{split_by}=1": [r for r in rows if str(r[split_by]) == "1"],
                                                      f"{split_by}=0": [r for r in rows if str(r[split_by]) == "0"]}
        for g, rs in groups.items():
            n = len(rs)
            rate = round(sum(int(r[lab]) for r in rs) / n, 3) if n >= MIN_CELL else None
            out.append({"age_band": name, "group": g, "rows": n, "outcome_rate": rate})
    return {"member": member, "split_by": split_by, "bands": out,
            "note": f"outcome_rate is None where a cell has fewer than {MIN_CELL} rows (small-cell suppression)."}
