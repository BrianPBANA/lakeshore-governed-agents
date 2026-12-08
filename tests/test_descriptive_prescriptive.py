"""Tests for the descriptive and prescriptive tools: month-over-month arithmetic and suppression,
the recommendation rule, and the approver workload forecast."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import specialists  # noqa: F401
from agent import tools as T
from specialists import prescriptive as RX

ACTS = {"request_home_visit": "act", "schedule_followup_call": "act", "flag_chart_for_pharmacist": "write"}


def test_month_over_month_change_is_the_difference_in_points():
    r = T.call("compare_month_over_month", {"member": "Lakeshore General", "month": 11})
    assert r["rate"] is not None and r["previous_rate"] is not None
    assert r["change_pp"] == round((r["rate"] - r["previous_rate"]) * 100, 1)
    assert "record_id" not in json.dumps(r)          # aggregates only


def test_month_over_month_suppresses_small_cells_and_rejects_bad_months():
    small = T.call("compare_month_over_month", {"member": "Pinecrest Rural", "month": 5})
    assert small["rate"] is None and "suppressed" in small["note"]    # Pinecrest has about 90 rows in total
    assert "error" in T.call("compare_month_over_month", {"member": "Lakeshore General", "month": 13})


def test_recommendation_rule_picks_home_visit_at_comorbidity_four():
    rec, why = RX._rule("HIGH", {"lives_alone": 0, "followup_scheduled": 1, "comorbidity_index": 4}, ACTS)
    assert rec == "request_home_visit" and "comorbidity index 4" in why
    rec, _ = RX._rule("HIGH", {"lives_alone": 0, "followup_scheduled": 1, "comorbidity_index": 3}, ACTS)
    assert rec == "schedule_followup_call"           # one point below the threshold: a call, not a home visit


def test_recommendation_rule_other_bands():
    alone = {"lives_alone": 1, "followup_scheduled": 0, "comorbidity_index": 0}
    assert RX._rule("HIGH", alone, ACTS)[0] == "request_home_visit"
    assert RX._rule("MEDIUM", {"num_medications": 12}, ACTS)[0] == "flag_chart_for_pharmacist"
    assert RX._rule("LOW", {"comorbidity_index": 9, "lives_alone": 1}, ACTS)[0] is None


def test_workload_forecast_counts_add_up_and_small_months_are_not_reported():
    r = T.call("workload_forecast", {"member": "Lakeshore General", "month": 11})
    assert r["home_visit_proposals"] + r["call_proposals"] == r["high_risk"]
    assert "error" in T.call("workload_forecast", {"member": "Pinecrest Rural", "month": 5})
