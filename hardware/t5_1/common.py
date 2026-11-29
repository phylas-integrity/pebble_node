"""T5.1 shared code: observation model regeneration (same law as pebble_twin post/burnup.py v2, with a
variable count time), model training (copied fit loop from ml/amortized.py), and metrics."""
from __future__ import annotations
import json, math, os, sys
import h5py, numpy as np, torch
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
NODE = os.path.dirname(os.path.dirname(HERE))
YD = os.path.join(os.path.dirname(NODE), "pebble_twin", "yade_demo")
RUNS = os.path.join(YD, "runs_scaled")
sys.path.insert(0, os.path.join(YD, "ml"))          # read-only import of the v2 MLP / splits
from amortized import MLP, split_masks, clopper      # noqa: E402

torch.set_num_threads(2)
Z90 = float(stats.norm.ppf(0.95))
LAMBDA134_PER_D = math.log(2) / (2.0652 * 365.25)
RATE137_AT_160, RATE134_AT_160, B_TARGET = 40.0, 24.0, 160.0
MAX_TRAIN = 10000


def load_features():
    with h5py.File(os.path.join(RUNS, "features_v2.h5"), "r") as h:
        d = {k: h[k][()] for k in h.keys()}
    model = json.load(open(os.path.join(RUNS, "burnup_model_v2.json")))
    return d, model


def regen_X(d, model, t_count, sigma_eff=None, seed=0):
    """Regenerate [cs137, cs134, pass_count] from the stored burnup y with count time t_count (s).
    Same law as post/burnup.py (v2): Poisson(eff a137 B t), Poisson(eff a134 B^2 exp(-lam t_cool) t),
    eff = per-run lognormal (stored factors, rescaled to sigma_eff if given), t_cool ~ U(0.3,1.0) d."""
    rng = np.random.default_rng(seed)
    B = d["y"]
    f = np.array([model["eff_run_factors"][str(r)] for r in d["run_id"]])
    if sigma_eff is not None:
        f = np.exp(np.log(f) * sigma_eff / model["sigma_eff_run"])
    t_cool = rng.uniform(*model["t_cool_range_d"], len(B))
    a137, a134 = RATE137_AT_160 / B_TARGET, RATE134_AT_160 / B_TARGET ** 2
    c137 = rng.poisson(f * a137 * B * t_count)
    c134 = rng.poisson(f * a134 * B ** 2 * np.exp(-LAMBDA134_PER_D * t_cool) * t_count)
    return np.c_[c137, c134, d["pass_index"]].astype(float)


def standardise(X, S):
    xm = X[S["train"]].mean(0); xs = X[S["train"]].std(0)
    xs = np.where(xs > 0, xs, 1.0)
    return (X - xm) / xs, xm, xs


def fit_nll(Ztr, ytr, Zva, yva, seed=1234, max_epochs=400, patience=25, lr=1e-3, bs=256):
    """Same loop as ml/amortized.py fit()."""
    torch.manual_seed(seed)
    model = MLP(Ztr.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    Xt, yt = torch.tensor(Ztr, dtype=torch.float32), torch.tensor(ytr, dtype=torch.float32)
    Xv, yv = torch.tensor(Zva, dtype=torch.float32), torch.tensor(yva, dtype=torch.float32)
    g = torch.Generator().manual_seed(seed)
    best, best_state, wait = math.inf, None, 0
    for ep in range(max_epochs):
        model.train()
        perm = torch.randperm(len(Xt), generator=g)
        for i in range(0, len(Xt), bs):
            b = perm[i:i + bs]
            m_, lv = model(Xt[b])
            loss = 0.5 * (lv + (yt[b] - m_) ** 2 / torch.exp(lv)).mean()
            opt.zero_grad(); loss.backward(); opt.step()
        model.eval()
        with torch.no_grad():
            m_, lv = model(Xv)
            vl = float(0.5 * (lv + (yv - m_) ** 2 / torch.exp(lv)).mean())
        if vl < best - 1e-5:
            best, wait = vl, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            wait += 1
            if wait >= patience:
                break
    model.load_state_dict(best_state)
    return model, {"epochs": ep + 1, "best_val_nll_std": best}


def train_rows(S, n=MAX_TRAIN, seed=7):
    idx = np.flatnonzero(S["train"])
    rng = np.random.default_rng(seed)
    return np.sort(rng.choice(idx, size=min(n, len(idx)), replace=False))


def predict(model_fn, Z, ym, ys):
    """model_fn(tensor)->(mu_std, logvar); returns (mu, sigma) in GWd/tHM."""
    with torch.no_grad():
        m_, lv = model_fn(torch.tensor(Z, dtype=torch.float32))
    return m_.numpy().astype(float) * ys + ym, np.exp(0.5 * lv.numpy().astype(float)) * ys
