"""TD.1: over-coverage diagnosis of the seismic toy posterior (report only). Reads seismic_toy (read only) -> results_TD_1.json."""
import json, os, sys
import numpy as np, torch, h5py
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.environ.get("SEISMIC_TOY_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "seismic_toy"))
sys.path[:0] = [os.path.join(ST, "sim"), os.path.join(ST, "feat")]
import params as P
import building
def _load_seismic_amortized(st):
    import importlib.util
    spec = importlib.util.spec_from_file_location("seismic_amortized", os.path.join(st, "ml", "seismic_amortized.py"))
    m = sys.modules.get("seismic_amortized")
    if m is None:
        m = importlib.util.module_from_spec(spec)
        sys.modules["seismic_amortized"] = m
        spec.loader.exec_module(m)
    return m
A = _load_seismic_amortized(ST)
import features as F
Z = A.Z90
KREP, SEED = 30, 20261103


def z_cov(z, t=1.0):
    return float(np.mean(np.abs(z) <= Z * t))


def boot(x, fn, n=2000, seed=0):
    r = np.random.default_rng(seed)
    idx = r.integers(0, len(x), (n, len(x)))
    b = np.array([fn(x[i]) for i in idx])
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


model = A.make_model(23)
model.load_state_dict(torch.load(os.path.join(ST, "ml", "model.pt")))
model.eval()
data = {n: A.load(n) for n in ("train_kb1e9", "train_kb3e9", "val", "test_in", "test_ood")}
pred = {n: A.predict(model, d[0]) for n, d in data.items()}
Xi, yi, ji = data["test_in"]
mi, si = pred["test_in"]
even, odd = np.arange(0, 500, 2), np.arange(1, 500, 2)
out = {"task": "TD.1", "scale": "toy", "z90": Z, "n_params": 5826}


def scale_block(y, m, s):
    r = y - m
    zz = r / s
    rms_z = float(np.sqrt(np.mean(zz ** 2)))
    rmse = float(np.sqrt(np.mean(r ** 2)))
    return {"n": int(len(y)), "rmse": rmse, "mean_sigma": float(s.mean()), "median_sigma": float(np.median(s)),
            "rms_sigma": float(np.sqrt(np.mean(s ** 2))),
            "ratio_mean_sigma_over_rmse": float(s.mean() / rmse),
            "ratio_rms_sigma_over_rmse": float(np.sqrt(np.mean(s ** 2)) / rmse),
            "rms_z": rms_z, "robust_std_z": float(stats.median_abs_deviation(zz, scale="normal")),
            "kurtosis_excess_z": float(stats.kurtosis(zz)), "coverage90": z_cov(zz),
            "coverage90_if_gaussian_with_rms_z": float(2 * stats.norm.cdf(Z / rms_z) - 1),
            "frac_abs_z_gt_1": float(np.mean(np.abs(zz) > 1))}


out["overall"] = {"test_in_odd": scale_block(yi[odd], mi[odd], si[odd]), "test_in_even": scale_block(yi[even], mi[even], si[even]),
                  "test_in_all": scale_block(yi, mi, si)}
for n in ("val", "train_kb1e9", "train_kb3e9", "test_ood"):
    out["overall"][n] = scale_block(data[n][1], *pred[n])

yo, mo_, so, jo = yi[odd], mi[odd], si[odd], ji[odd]
zo = (yo - mo_) / so
hit = np.abs(zo) <= Z
tot_ex = float(hit.sum() - 0.9 * len(hit))


def grp(sel):
    if not sel.any():
        return None
    b = scale_block(yo[sel], mo_[sel], so[sel])
    b["excess_hits"] = float(hit[sel].sum() - 0.9 * sel.sum())
    b["share_of_total_excess_hits"] = b["excess_hits"] / tot_ex
    return b


out["total_excess_hits_odd"] = tot_ex
out["n_hits_odd"] = int(hit.sum())
out["by_d_bin"] = {}
for a, b in P.D_BINS:
    sel = (yo == 0) if a == b == 0 else (yo > a) & (yo <= b)
    out["by_d_bin"]["0" if a == b == 0 else f"{a:.1f}-{b:.1f}"] = grp(sel)
out["by_storey"] = {str(k): grp(jo == k) for k in range(6)}
d0 = yo == 0
out["undamaged_split"] = {"d0": grp(d0), "d_gt0": grp(~d0),
                          "coverage_if_d0_records_removed": float(hit[~d0].mean()), "coverage_d0_only": float(hit[d0].mean())}

# C. sensor-noise floor: regenerate each test_in record noise-free (same seed), redraw sensor noise KREP times
rng = np.random.default_rng(SEED)
with h5py.File(F.OUT, "r") as h:
    mu_tr, sd_tr, med = h["train_mean"][()], h["train_std"][()], h["peak_median"][()]


def feats(base, roof):
    grid, peaks, _, _ = F.tf_features(base, roof)
    X = np.hstack([grid, np.where(np.isnan(peaks), med, peaks)])
    return ((X - mu_tr) / sd_tr).astype(np.float32)


hf = h5py.File(os.path.join(ST, "data", "test_in.h5"), "r")
seeds = hf["seed"][()]
building.NOISE_REL_RMS = 0.0          # in-process override only; seismic_toy files untouched
clean = [building.simulate(int(sd), 1.0e9) for sd in seeds]
building.NOISE_REL_RMS = P.NOISE_REL_RMS
assert np.array_equal(np.array([c["d"] for c in clean]), hf["d"][()])
cb = np.array([c["base_acc"] for c in clean])
cr = np.array([c["roof_acc"] for c in clean])
# the stored noisy trace minus the clean trace must have the stated relative noise rms
dev = float(np.median(np.std(hf["base_acc"][()] - cb, 1) / np.sqrt(np.mean(cb ** 2, 1))))
X0 = feats(cb, cr)
m0, _ = A.predict(model, X0)
reps = np.empty((KREP, 500))
for k in range(KREP):
    nb = cb + P.NOISE_REL_RMS * np.sqrt(np.mean(cb ** 2, 1, keepdims=True)) * rng.standard_normal(cb.shape)
    nr = cr + P.NOISE_REL_RMS * np.sqrt(np.mean(cr ** 2, 1, keepdims=True)) * rng.standard_normal(cr.shape)
    reps[k] = A.predict(model, feats(nb, nr))[0]
sd_noise = reps.std(0, ddof=1)
bias0 = m0 - yi
sel = odd
res = mi[sel] - yi[sel]
d0s = yi[sel] == 0
out["noise_floor"] = {
    "n_noise_reps": KREP, "seed": SEED, "stored_minus_clean_base_rel_rms_median": dev,
    "rms_noise_induced_mu_sd": float(np.sqrt(np.mean(sd_noise[sel] ** 2))),
    "rmse_noise_free_mu_vs_y": float(np.sqrt(np.mean(bias0[sel] ** 2))),
    "rmse_noisy_mu_vs_y": float(np.sqrt(np.mean(res ** 2))),
    "var_share_noise_of_resid_ms": float(np.mean(sd_noise[sel] ** 2) / np.mean(res ** 2)),
    "var_share_noise_free_bias_of_resid_ms": float(np.mean(bias0[sel] ** 2) / np.mean(res ** 2)),
    "rms_predicted_sigma": float(np.sqrt(np.mean(si[sel] ** 2))),
    "ratio_rms_sigma_over_rms_noise_sd": float(np.sqrt(np.mean(si[sel] ** 2)) / np.sqrt(np.mean(sd_noise[sel] ** 2))),
    "ratio_rms_sigma_over_rmse_noise_free": float(np.sqrt(np.mean(si[sel] ** 2)) / np.sqrt(np.mean(bias0[sel] ** 2))),
    "median_ratio_sigma_over_noise_sd": float(np.median(si[sel] / sd_noise[sel])),
    "frac_records_sigma_below_noise_sd": float(np.mean(si[sel] < sd_noise[sel])),
    "coverage_noise_only_interval_mu_pm_z_sd": float(np.mean(np.abs(res) <= Z * sd_noise[sel])),
    "coverage_noise_free_mu_with_sigma": float(np.mean(np.abs(-bias0[sel]) <= Z * si[sel])),
    "coverage_noise_free_mu_with_noise_sd": float(np.mean(np.abs(bias0[sel]) <= Z * sd_noise[sel])),
    "rms_noise_sd_d0": float(np.sqrt(np.mean(sd_noise[sel][d0s] ** 2))),
    "rms_noise_sd_d_gt0": float(np.sqrt(np.mean(sd_noise[sel][~d0s] ** 2))),
    "rms_sigma_d0": float(np.sqrt(np.mean(si[sel][d0s] ** 2))), "rms_sigma_d_gt0": float(np.sqrt(np.mean(si[sel][~d0s] ** 2))),
    "rmse_d0": float(np.sqrt(np.mean(res[d0s] ** 2))), "rmse_d_gt0": float(np.sqrt(np.mean(res[~d0s] ** 2))),
}


# D. training dynamics: replay training (same code path), log per epoch
def replay():
    tr = [data[s] for s in P.TRAIN_SETS]
    Xtr, ytr = np.concatenate([t[0] for t in tr]), np.concatenate([t[1] for t in tr])
    Xva, yva = data["val"][0], data["val"][1]
    torch.manual_seed(P.TORCH_SEED)
    mdl = A.make_model(23)
    opt = torch.optim.Adam(mdl.parameters(), lr=P.LR)
    Xt, yt, Xv, yv = map(torch.from_numpy, (Xtr, ytr, Xva, yva))
    g = torch.Generator().manual_seed(P.TORCH_SEED)
    best, wait, rows, bep = np.inf, 0, [], 0
    for ep in range(P.MAX_EPOCHS):
        mdl.train()
        perm = torch.randperm(len(Xt), generator=g)
        for i in range(0, len(Xt), P.BATCH):
            b = perm[i:i + P.BATCH]
            opt.zero_grad()
            A.nll(mdl(Xt[b]), yt[b]).backward()
            opt.step()
        mdl.eval()
        with torch.no_grad():
            v = float(A.nll(mdl(Xv), yv))
            tl = float(A.nll(mdl(Xt), yt))
        mt, st = A.predict(mdl, Xtr)
        mv, sv = A.predict(mdl, Xva)
        mte, ste = A.predict(mdl, Xi[odd])
        rows.append({"epoch": ep + 1, "train_nll": tl, "val_nll": v,
                     "train_ratio_mean_sigma_over_rmse": float(st.mean() / np.sqrt(np.mean((mt - ytr) ** 2))),
                     "val_ratio": float(sv.mean() / np.sqrt(np.mean((mv - yva) ** 2))),
                     "val_cov90": float(np.mean(np.abs(yva - mv) <= Z * sv)),
                     "test_odd_ratio": float(ste.mean() / np.sqrt(np.mean((mte - yi[odd]) ** 2))),
                     "test_odd_cov90": float(np.mean(np.abs(yi[odd] - mte) <= Z * ste))})
        if v < best - 1e-6:
            best, wait, bep = v, 0, ep + 1
        else:
            wait += 1
            if wait >= P.PATIENCE:
                break
    return rows, bep


rows, best_ep = replay()
res0 = json.load(open(os.path.join(ST, "ml", "results_seismic.json")))
out["training"] = {
    "epochs_run": len(rows), "best_epoch": best_ep, "published_epochs_run": res0["epochs_run"],
    "published_best_val_nll": res0["best_val_nll"], "replay_best_val_nll": min(r["val_nll"] for r in rows),
    "replay_matches_published": bool(abs(min(r["val_nll"] for r in rows) - res0["best_val_nll"]) < 1e-4 and len(rows) == res0["epochs_run"]),
    "per_epoch": rows, "at_best_epoch": rows[best_ep - 1], "at_last_epoch": rows[-1],
    "sets_ratio_at_saved_model": {n: out["overall"][n]["ratio_mean_sigma_over_rmse"] for n in ("train_kb1e9", "train_kb3e9", "val", "test_in_odd")},
    "sets_cov90_at_saved_model": {n: out["overall"][n]["coverage90"] for n in ("train_kb1e9", "train_kb3e9", "val", "test_in_odd")}}


# E. single-temperature recalibration
def temp_eval(fit, ev):
    zf = (yi[fit] - mi[fit]) / si[fit]
    cands = {"T_nll_rms_z": float(np.sqrt(np.mean(zf ** 2))), "T_q90": float(np.quantile(np.abs(zf), 0.9, method="higher") / Z)}
    r = {}
    for k, T in cands.items():
        s2 = si[ev] * T
        zz = (yi[ev] - mi[ev]) / s2
        h = (np.abs(zz) <= Z).astype(float)
        r[k] = {"T": T, "coverage90": float(h.mean()), "coverage90_boot95ci": boot(h, np.mean), "mean_width90": float(np.mean(2 * Z * s2)),
                "nll": float(np.mean(0.5 * np.log(2 * np.pi * s2 ** 2) + 0.5 * zz ** 2)),
                "max_abs_calib_gap": float(max(abs(np.mean(np.abs(zz) <= stats.norm.ppf(0.5 + L / 200)) - L / 100) for L in P.LEVELS))}
    z1 = (yi[ev] - mi[ev]) / si[ev]
    r["uncalibrated"] = {"coverage90": float(np.mean(np.abs(z1) <= Z)), "mean_width90": float(np.mean(2 * Z * si[ev])),
                         "nll": float(np.mean(0.5 * np.log(2 * np.pi * si[ev] ** 2) + 0.5 * z1 ** 2)),
                         "max_abs_calib_gap": float(max(abs(np.mean(np.abs(z1) <= stats.norm.ppf(0.5 + L / 200)) - L / 100) for L in P.LEVELS))}
    return r


out["recalibration"] = {"even_to_odd": temp_eval(even, odd), "odd_to_even_swap": temp_eval(odd, even)}
out["T_for_exact_90_on_odd_diagnostic"] = float(np.quantile(np.abs(zo), 0.9, method="higher") / Z)
json.dump(out, open(os.path.join(HERE, "results_TD_1.json"), "w"), indent=1)
print("replay ok", out["training"]["replay_matches_published"], best_ep, len(rows), "noise dev", dev)
