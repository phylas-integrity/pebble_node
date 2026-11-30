"""T5.2 step 1 (host): reproduce float32 coverage on the held-out set; save standardised test inputs."""
import json, os, sys
import numpy as np, torch, h5py
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.environ.get("PEBBLE_TWIN_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "pebble_twin")), "yade_demo")
RUNS = os.path.join(SRC, "runs_scaled")
torch.set_num_threads(2)
sys.path.insert(0, SRC)
from ml.amortized import MLP, split_masks, Z90

with h5py.File(os.path.join(RUNS, "features_v2.h5"), "r") as h:
    d = {k: h[k][()] for k in h.keys()}
S = split_masks(d)
ck = torch.load(os.path.join(RUNS, "model_observed_v2.pt"), weights_only=False)
res = json.load(open(os.path.join(RUNS, "ml_results_v2.json")))["observed"]
st = res["standardisation"]
xm, xs = np.array(st["x_mean"]), np.array(st["x_std"]); ym, ys = st["y_mean"], st["y_std"]
assert np.allclose(ck["x_mean"], xm) and np.allclose(ck["x_std"], xs)
X = d["X"].astype(float)
Z = np.nan_to_num((X - xm) / xs, nan=0.0)
t = S["test_a"]
Zt = Z[t].astype(np.float32); y = d["y"].astype(float)[t]
groups = (d["run_id"] * 100000 + d["pebble"])[t]
model = MLP(3); model.load_state_dict(ck["state_dict"]); model.eval()
with torch.no_grad():
    mu, lv = model(torch.tensor(Zt))
mu, lv = mu.numpy(), lv.numpy()
m = mu * ys + ym; s = np.exp(0.5 * lv) * ys
cov = float(np.mean((y >= m - Z90 * s) & (y <= m + Z90 * s)))
print("n", len(y), "float32 cov90", cov, "published", res["test_a"]["coverage90"])
np.savez_compressed(os.path.join(HERE, "heldout_inputs.npz"), Z=Zt, y=y, groups=groups, mu_f32=mu, lv_f32=lv,
                    ym=ym, ys=ys, cov_f32=cov)
# weights for the numpy fallback / analytic estimate
sd = {k: v.numpy() for k, v in ck["state_dict"].items()}
np.savez(os.path.join(HERE, "weights.npz"), **{k.replace(".", "_"): v for k, v in sd.items()})
print({k: v.shape for k, v in sd.items()}, "Z range", Zt.min(), Zt.max())
print("weight absmax", {k: float(np.abs(v).max()) for k, v in sd.items()})
