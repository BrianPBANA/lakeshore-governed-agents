"""Tests for the tools this team added (Step 4 and 5) and for the privacy rule: aggregates only, small cells suppressed."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import specialists  # noqa: F401
import config
from agent import tools as T

HARBOR = "Harbor Children's and Adults"
NEW = ["compare_month_over_month", "top_segments_consortium_wide", "feature_sign_by_member", "explain_change",
       "segment_driver", "calibration_check", "what_if", "workload_forecast"]


def test_new_tools_registered_with_kinds():
    for n in NEW:
        assert n in T.TOOLS
    assert len(T.TOOLS) >= 20


def test_month_over_month_matches_known_rates():
    r = T.call("compare_month_over_month", {"member": config.HOME_MEMBER, "month": 11})
    assert r["rate"] == 0.415 and r["previous_rate"] == 0.342 and r["change_pp"] == 7.3


def test_consortium_wide_returns_counts_not_rows():
    r = T.call("top_segments_consortium_wide", {"segment": "payer"})
    assert set(r["top"][0]) == {"value", "rows", "outcome_rate"}
    assert "records" not in json.dumps(r)


def test_sign_difference_finds_harbor_lives_alone():
    r = T.call("feature_sign_by_member", {"feature": "lives_alone"})
    assert [x["member"] for x in r["sign_differs_significantly"]] == [HARBOR]


def test_sign_difference_does_not_flag_a_consistent_feature():
    r = T.call("feature_sign_by_member", {"feature": "prior_admissions_12m"})
    assert r["sign_differs_significantly"] == []


def test_calibration_shows_harbor_overprediction_for_lives_alone():
    r = T.call("calibration_check", {"member": HARBOR, "feature": "lives_alone"})
    assert r["lives_alone=1"]["gap_pp"] > 10 and r["lives_alone=0"]["gap_pp"] < -5


def test_small_cells_are_suppressed():
    r = T.call("explain_change", {"member": "Pinecrest Rural", "month": 1})
    assert "error" in r or r["rows_in_month"] >= 10


def test_what_if_does_not_change_the_record_and_is_scoped():
    before = T.call("predict_record", {"member": config.HOME_MEMBER, "record_id": "LG-02374"})["probability"]
    T.call("what_if", {"member": config.HOME_MEMBER, "record_id": "LG-02374", "feature": "followup_scheduled", "value": 1})
    assert T.call("predict_record", {"member": config.HOME_MEMBER, "record_id": "LG-02374"})["probability"] == before


def test_recommendation_rule_uses_record_facts():
    r = T.call("recommend_action", {"member": config.HOME_MEMBER, "record_id": "LG-02374"})
    assert r["band"] == "HIGH" and r["recommended_action"] in {"request_home_visit", "schedule_followup_call"}
    assert r["rule_fired"] and r["record_facts"] and "change_discharge_decision" in r["never_available_to_the_agent"]


def test_workload_forecast_counts_only():
    r = T.call("workload_forecast", {"member": config.HOME_MEMBER, "month": 11})
    assert r["actions_needing_human_approval"] == r["high_risk"] > 0
    assert "record_id" not in json.dumps(r)


def test_no_tool_returns_a_second_members_rows():
    """Aggregate tools take a member name and return numbers; none returns a list of raw rows."""
    for name, args in [("summarize_member", {"member": HARBOR}), ("segment_breakdown", {"member": HARBOR, "segment": "ward"}),
                       ("compare_members", {"member_a": HARBOR, "member_b": config.HOME_MEMBER}), ("rank_drivers", {"member": HARBOR})]:
        s = json.dumps(T.call(name, args))
        assert "HB-0" not in s and "LG-0" not in s, name


def test_workload_split_adds_up_and_matches_the_rule():
    r = T.call("workload_forecast", {"member": config.HOME_MEMBER, "month": 11})
    assert r["home_visit_proposals"] + r["call_proposals"] == r["high_risk"]
    assert r["home_visit_proposals"] > r["call_proposals"] > 0
