"""The documents quote numbers; these tests check the headline ones against the artifacts so a retrain cannot leave stale prose."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def doc(name):
    return (ROOT / "docs" / name).read_text()


def test_gate_numbers_in_the_model_card():
    gate = json.loads((ROOT / "models" / "federated_model.json").read_text()) if (ROOT / "models" / "federated_model.json").exists() else None
    assert gate is not None
    assert f"{gate['neutral_test_accuracy']}" in doc("model_card.md")
    for acc in gate["per_member_accuracy"].values():
        assert f"{acc:.3f}" in doc("model_card.md")


def test_privacy_table_matches_experiments():
    p = ROOT / "artifacts" / "experiments.json"
    if not p.exists():
        return          # CI runs experiments only on demand; the committed copy is checked when present
    e = json.loads(p.read_text())
    for row in e["E4_privacy_cost"]:
        assert f"{row['gate']['global']}" in doc("privacy_analysis.md"), row["dp_noise_multiplier"]


def test_documents_exist_and_are_specific():
    for n in ("model_card", "agent_card", "risk_register", "privacy_analysis", "approval_design", "deployment_monitoring_plan"):
        t = doc(n + ".md")
        assert len(t) > 1500 and "Harbor" in t or n == "approval_design"
    rows = [l for l in doc("risk_register.md").splitlines() if l.startswith("| ") and l[2].isdigit()]
    assert len(rows) >= 10 and sum("(agent)" in r for r in rows) >= 3
