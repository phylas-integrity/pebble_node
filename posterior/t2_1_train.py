"""T2.1 scalar baseline: heteroscedastic Gaussian-NLL MLP, inputs [Cs137 peak, Cs134 peak, pass, sensitivity_measured] -> burnup.
(pebble_twin/yade_demo/ml/amortized.py is not present in this repo; structure follows the same Gaussian-NLL posterior MLP idea.)
Training data: split train rows (pebble-clustered), spectra REGENERATED K times with fresh per-pebble sensitivity ~ U[0.85,1.15],
fresh Poisson noise, and fresh check-source noise N(0,2%) per pebble (nuisance draws). Cal rows (split cal, existing spectra, in-interval)
are used for early stopping and split conformal scaling (one random row per pebble key, so scores are pebble-clustered).
    python -m posterior.t2_1_train
"""
import json, os, sys, time
import h5py, numpy as np, torch
from measurement import gen_spectra as G, peaks as P

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PD = os.path.join(ROOT, "posterior")
K_AUG, SEED, PEAK_SCALE = 6, 2101, 1.0e3
torch.set_num_threads(2)


def feats(n137, n134, pas, smeas):
    return np.stack([np.arcsinh(n137 / PEAK_SCALE), np.arcsinh(n134 / PEAK_SCALE), pas / 10.0, smeas], 1).astype(np.float32)


def make_train(sp, f):
    cache = os.path.join(PD, "t2_1_traincache.npz")
    if os.path.exists(cache):
        z = np.load(cache); return z["X"], z["y"], z["key"]
    G.init_omega()
    tr = np.array(sp["train"]); rng = np.random.default_rng(SEED)
    b, c, cs_, pas = f["burnup_true"][tr], f["cooling_h"][tr], f["count_s"][tr], f["pass_index"][tr]
    key = f["run_id"][tr].astype(np.int64) * 100000 + f["pebble_id"][tr]
    uk, inv = np.unique(key, return_inverse=True)
    bg = G.default_background_cps("hpge"); Xs, ys, ks = [], [], []
    for k in range(K_AUG):
        s = rng.uniform(0.85, 1.15, len(uk))[inv]
        sm = s * (1 + rng.normal(0, 0.02, len(uk)))[inv]
        hp = np.array([G.gen_spectra_nb(b[i], c[i], s[i], bg, cs_[i], "hpge", 1024, rng) for i in range(len(tr))], dtype=np.int32)
        n137, n134 = P.ml_cs137(hp, "hpge", c, nb=1024, return_cs134=True)
        Xs.append(feats(n137, n134, pas, sm)); ys.append(b); ks.append(key)
        print("aug", k, flush=True)
    X, y, kk = np.concatenate(Xs), np.concatenate(ys), np.concatenate(ks)
    np.savez(cache, X=X, y=y, key=kk)
    return X, y, kk


def net():
    return torch.nn.Sequential(torch.nn.Linear(4, 128), torch.nn.SiLU(), torch.nn.Linear(128, 128), torch.nn.SiLU(),
                               torch.nn.Linear(128, 128), torch.nn.SiLU(), torch.nn.Linear(128, 2))


YS = 100.0


def predict(m, X):
    with torch.no_grad():
        o = m(torch.as_tensor(X)).numpy().astype(np.float64)
    return o[:, 0] * YS, np.exp(0.5 * o[:, 1]) * YS     # mean, sd in GWd/tHM


def nll(y, mu, sd):
    return 0.5 * np.log(2 * np.pi * sd ** 2) + 0.5 * ((y - mu) / sd) ** 2


def main():
    t0 = time.time()
    sp = json.load(open(os.path.join(PD, "split.json")))
    with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as h:
        f = {k: h[k][()] for k in ("burnup_true", "cooling_h", "count_s", "pass_index", "run_id", "pebble_id", "sensitivity_true",
                                   "net_cs137_tmpl_hpge", "net_cs134_tmpl_hpge")}
    X, y, _ = make_train(sp, f)
    ca = np.array(sp["cal"]); rng = np.random.default_rng(SEED + 1)
    ckey = f["run_id"][ca].astype(np.int64) * 100000 + f["pebble_id"][ca]
    uk, inv = np.unique(ckey, return_inverse=True)
    smc = (f["sensitivity_true"][ca] * (1 + rng.normal(0, 0.02, len(uk))[inv]))
    Xc = feats(f["net_cs137_tmpl_hpge"][ca], f["net_cs134_tmpl_hpge"][ca], f["pass_index"][ca], smc)
    yc = f["burnup_true"][ca]
    torch.manual_seed(SEED)
    m = net(); opt = torch.optim.Adam(m.parameters(), 2e-3)
    Xt, yt = torch.as_tensor(X), torch.as_tensor((y / YS).astype(np.float32))
    best, bs, bad, hist = 1e9, None, 0, []
    for ep in range(300):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 256):
            ix = perm[i:i + 256]; o = m(Xt[ix])
            loss = (0.5 * o[:, 1] + 0.5 * (yt[ix] - o[:, 0]) ** 2 * torch.exp(-o[:, 1])).mean()
            opt.zero_grad(); loss.backward(); opt.step()
        mu, sd = predict(m, Xc); v = float(nll(yc, mu, sd).mean()); hist.append(v)
        if v < best - 1e-4: best, bs, bad = v, {k: t.clone() for k, t in m.state_dict().items()}, 0
        else: bad += 1
        if ep % 10 == 0: print(ep, v, time.time() - t0, flush=True)
        if bad >= 25: break
        for g in opt.param_groups: g["lr"] = 2e-3 * 0.5 * (1 + np.cos(np.pi * min(ep, 250) / 250))
    m.load_state_dict(bs); torch.save(bs, os.path.join(PD, "t2_1_model.pt"))
    # split conformal on normalised scores, one random row per pebble key
    mu, sd = predict(m, Xc); score = np.abs(yc - mu) / sd
    pick = np.array([rng.choice(np.flatnonzero(inv == j)) for j in range(len(uk))])
    sc = np.sort(score[pick]); nc = len(sc)
    q = float(sc[min(nc - 1, int(np.ceil((nc + 1) * 0.9)) - 1)])
    json.dump(dict(conformal_q=q, n_cal_pebbles=int(nc), gauss_q=1.6449, epochs=len(hist), best_cal_nll=best, train_rows=int(len(X)),
                   k_aug=K_AUG, cal_nll_in_interval=best, runtime_s=time.time() - t0), open(os.path.join(PD, "t2_1_fit.json"), "w"), indent=1)
    print("done", q, time.time() - t0)


if __name__ == "__main__":
    main()
