"""Predictive check for the elderly subgroup: is the federated model calibrated for Harbor's patients aged 65+?"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import specialists  # noqa: F401
from agent import policy as P
from agent import tools as T

HARBOR = "Harbor Children's and Adults"


def test_harbor_elderly_ranking_is_reversed():
    r = T.call("calibration_in_subgroup", {"member": HARBOR, "feature": "lives_alone", "min_age": 65})
    alone, not_alone = r["groups"]["lives_alone=1"], r["groups"]["lives_alone=0"]
    assert alone["gap_pp"] > 0 > not_alone["gap_pp"]
    assert r["ranking_reversed"] is True


def test_lakeshore_elderly_ranking_is_not_reversed():
    r = T.call("calibration_in_subgroup", {"member": "Lakeshore General", "feature": "lives_alone", "min_age": 65})
    assert r["ranking_reversed"] is False


def test_subgroup_calibration_is_aggregate_only():
    r = T.call("calibration_in_subgroup", {"member": HARBOR, "feature": "lives_alone"})
    assert "record_id" not in json.dumps(r)


def test_tool_allowed_by_policy():
    pol = P.load_policy()
    assert "calibration_in_subgroup" in pol["allowed_tools"] and P.precheck(pol) == []
