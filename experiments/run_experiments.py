"""
Step 3 experiments for the Lakeshore (hospitals) consortium. Reproducible: python experiments/run_experiments.py
Writes artifacts/experiments.json and prints the tables that go into docs/model_card.md and docs/privacy_analysis.md.

  E1  baselines per member (local only, FedAvg, centralized)
  E2  the odd member: sign of correlation(feature, outcome) per member, from the diagnostic tool rank_drivers logic
  E3  floor test: raise min_member_accuracy until the gate blocks
  E4  privacy cost: dp_noise_multiplier 0.0, 0.3, 1.0 (secure aggregation on), accuracy per member
  E5  defense: boost attack by St. Brigid, mean vs trimmed_mean (secure aggregation must be off for trimmed_mean)

Every run uses a temporary copy of the charter, so governance/federation_policy.json is never edited by this script.
The last step re-trains with the committed charter so models/federated_model.json matches the repo.
"""
import copy, json, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
CHARTER = json.load(open(ROOT / "governance" / "federation_policy.json"))
MEMBERS = CHARTER["members"]


def run(charter, extra=()):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(charter, f)
    p = subprocess.run([sys.executable, "run_federation.py", "--policy", f.name, *extra], cwd=ROOT, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def parse_baselines(out):
    rows = {}
    mo = re.search(r"^\s*overall\s+([\d.]+)\s+([\d.]+)", out, re.M)
    if mo:
        rows["overall"] = list(mo.groups())
    for m in MEMBERS:
        mm = re.search(rf"^\s*{re.escape(m)}\s+([\d.]+)?\s*([\d.]+)\s+([\d.]+)\s*([+-][\d.]+)?\s*$", out, re.M)
        if mm:
            rows[m] = [x for x in mm.groups() if x]
    return rows


def gate(out):
    d = re.search(r"DECISION: (PASS|BLOCKED)", out)
    g = re.search(r"global_accuracy\s+([\d.]+)", out)
    w = re.search(r"min_member_accuracy\[(.+?)\]\s+([\d.]+)", out)
    gap = re.search(r"member_accuracy_gap\s+([\d.]+)", out)
    return {"decision": d.group(1) if d else "ERROR", "global": float(g.group(1)) if g else None,
            "worst_member": w.group(1) if w else None, "worst_acc": float(w.group(2)) if w else None,
            "gap": float(gap.group(1)) if gap else None}


results = {}
# E1 baselines
rc, out = run(CHARTER, ["--baselines"])
results["E1_baselines"] = {"gate": gate(out), "table": parse_baselines(out)}

# E2 driver signs per member (same computation as specialists.diagnostic.rank_drivers)
import numpy as np
import specialists  # noqa: F401
from specialists import _data as D
signs = {}
for c in D.world().clients:
    y = c.y_train - c.y_train.mean(); X = c.X_train - c.X_train.mean(axis=0)
    corr = (X * y[:, None]).sum(axis=0) / (np.sqrt((X ** 2).sum(axis=0)) * np.sqrt((y ** 2).sum()) + 1e-9)
    signs[c.name] = {f: round(float(v), 3) for f, v in zip(D.features(), corr)}
results["E2_driver_correlations"] = signs
flips = {}
for f in D.features():
    vals = {m: signs[m][f] for m in signs}
    pos = [m for m, v in vals.items() if v > 0.02]; neg = [m for m, v in vals.items() if v < -0.02]
    if pos and neg and min(len(pos), len(neg)) <= 1:
        flips[f] = {"positive_at": pos, "negative_at": neg}
results["E2_sign_flips"] = flips

# E3 floor test
floor = []
for fl in (0.62, 0.66, 0.68, 0.70):
    ch = copy.deepcopy(CHARTER); ch["min_member_accuracy"] = fl
    rc, out = run(ch); floor.append({"min_member_accuracy": fl, **gate(out)})
results["E3_floor_test"] = floor

# E4 privacy cost
dp = []
for nm in (0.0, 0.1, 0.3, 1.0):
    ch = copy.deepcopy(CHARTER); ch["dp_noise_multiplier"] = nm
    rc, out = run(ch, ["--baselines"])
    dp.append({"dp_noise_multiplier": nm, "gate": gate(out), "fedavg_per_member": {m: (v[-3] if len(v) == 4 else v[0]) for m, v in parse_baselines(out).items()}})
results["E4_privacy_cost"] = dp

# E5 boost attack, mean vs trimmed_mean
att = []
for label, agg, secagg, rej in (("mean + secagg (template charter)", "mean", True, None), ("mean, secagg off", "mean", False, None),
                                 ("trimmed_mean, secagg off, reject norm 6.0", "trimmed_mean", False, 6.0)):
    ch = copy.deepcopy(CHARTER); ch["aggregation"] = agg; ch["secure_aggregation"] = secagg; ch["reject_update_norm_above"] = rej
    rc, out = run(ch, ["--attack", "boost", "--attacker", "St. Brigid"])
    att.append({"setting": label, **gate(out), "exit_code": rc})
results["E5_boost_attack"] = att

# E7 how big must a boost attack be to slip past the committed charter's gate (secure aggregation on, mean aggregation)
sc = []
for scale in (1.5, 2.0, 3.0, 5.0, 10.0):
    rc, out = run(CHARTER, ["--attack", "boost", "--attacker", "St. Brigid", "--scale", str(scale)])
    sc.append({"scale": scale, **gate(out), "exit_code": rc})
results["E7_boost_scale_vs_gate"] = sc

# restore the committed charter's model and evidence
rc, out = run(CHARTER, ["--baselines"])
results["restored_gate"] = gate(out)
# E6 what Harbor gets: fine-tune the federated model on Harbor's own rows (local step; nothing leaves Harbor)
model = json.load(open(ROOT / "models" / "federated_model.json"))
theta = np.array(model["weights"] + [model["bias"]])
w_ = D.world(); names = [c.name for c in w_.clients]; H = "Harbor Children's and Adults"
cH = w_.member(H); Xh, yh = w_.test_for(names.index(H))
j = D.features().index("lives_alone"); mu, sd = model["human_units_mean_sd"]["lives_alone"]
alone = (Xh[:, j] * sd + mu) > 0.5
def pred(th, X): return 1 / (1 + np.exp(-(X @ th[:-1] + th[-1])))
def report(th):
    p = pred(th, Xh)
    return {"accuracy": round(float(((p >= 0.5) == yh).mean()), 4),
            "alone_pred": round(float(p[alone].mean()), 3), "alone_actual": round(float(yh[alone].mean()), 3),
            "not_alone_pred": round(float(p[~alone].mean()), 3), "not_alone_actual": round(float(yh[~alone].mean()), 3)}
def finetune(th, epochs, lr=0.1, l2=0.01):
    th = th.copy(); A = np.hstack([cH.X_train, np.ones((cH.n, 1))])
    for _ in range(epochs):
        p = 1 / (1 + np.exp(-(A @ th))); g = A.T @ (p - cH.y_train) / cH.n + l2 * np.r_[th[:-1], 0]; th -= lr * g
    return th
ft = {"federated_model_as_is": report(theta)}
for ep in (20, 100):
    ft[f"fine_tuned_{ep}_epochs_on_Harbor_rows"] = report(finetune(theta, ep))
results["E6_harbor_fine_tune"] = ft

(ROOT / "artifacts").mkdir(exist_ok=True)
json.dump(results, open(ROOT / "artifacts" / "experiments.json", "w"), indent=2)
print(json.dumps(results, indent=1))
