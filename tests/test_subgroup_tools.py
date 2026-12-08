"""Descriptive and diagnostic tools for the elderly subgroup check (starter question 5)."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import specialists  # noqa: F401
from agent import policy as P
from agent import tools as T

HARBOR = "Harbor Children's and Adults"


def test_age_band_rates_are_aggregate_and_suppressed():
    r = T.call("rate_by_age_band", {"member": "Pinecrest Rural", "split_by": "lives_alone"})
    assert "record_id" not in json.dumps(r)
    assert any(b["outcome_rate"] is None for b in r["bands"])   # some Pinecrest cells are under 10 rows


def test_age_band_split_shows_harbor_pattern():
    r = T.call("rate_by_age_band", {"member": HARBOR, "split_by": "lives_alone"})
    b = {(x["age_band"], x["group"]): x["outcome_rate"] for x in r["bands"]}
    assert b[("75-84", "lives_alone=1")] is not None


def test_harbor_flip_holds_for_elderly():
    r = T.call("feature_sign_in_subgroup", {"feature": "lives_alone", "min_age": 65})
    by = {x["member"]: x["correlation"] for x in r["by_member"]}
    assert by[HARBOR] < 0 < by["Lakeshore General"]
    assert any(f["member"] == HARBOR for f in r["sign_differs"])


def test_new_tools_allowed_by_policy():
    pol = P.load_policy()
    assert {"rate_by_age_band", "feature_sign_in_subgroup"} <= set(pol["allowed_tools"])
    assert P.precheck(pol) == []
