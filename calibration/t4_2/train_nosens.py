"""T4.2 WITHOUT-sensitivity baseline training (design: DESIGN.md). Run from repo root: python -m calibration.t4_2.train_nosens"""
import json, os, time
import h5py, numpy as np, torch
from posterior.t2_1_train import PD, ROOT, SEED, predict, nll
torch.set_num_threads(2)
YS = 100.0
OUT = os.path.join(ROOT, "calibration", "t4_2")


def feats_ns(n137, n134, pas, live, cs, R0):
    d = live * cs
    return np.stack([np.arcsinh(n137 / d / R0), np.arcsinh(n134 / d / R0), 1 / np.sqrt(np.maximum(n137, 1)),
                     1 / np.sqrt(np.maximum(n134, 1)), pas / 10.0], 1).astype(np.float32)


def mk(w):
    return torch.nn.Sequential(torch.nn.Linear(5, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(),
                               torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, 2))


def fit(width, Xt, yt, Xc, yc):
    torch.manual_seed(SEED); m = mk(width)
    opt = torch.optim.Adam(m.parameters(), 2e-3); best, bs, bad, ne = 1e9, None, 0, 0
    for ep in range(300):
        perm = torch.randperm(len(Xt))
        for i in range(0, len(Xt), 256):
            ix = perm[i:i + 256]; o = m(Xt[ix])
            loss = (0.5 * o[:, 1] + 0.5 * (yt[ix] - o[:, 0]) ** 2 * torch.exp(-o[:, 1])).mean()
            opt.zero_grad(); loss.backward(); opt.step()
        mu, sd = predict(m, Xc); v = float(nll(yc, mu, sd).mean())
        if v < best - 1e-4: best, bs, bad, ne = v, {k: t.clone() for k, t in m.state_dict().items()}, 0, ep + 1
        else: bad += 1
        if ep % 10 == 0: print(width, ep, v, flush=True)
        if bad >= 25: break
        for g in opt.param_groups: g["lr"] = 2e-3 * 0.5 * (1 + np.cos(np.pi * min(ep, 250) / 250))
    m.load_state_dict(bs); return m, best, ne


def main():
    t0 = time.time()
    sp = json.load(open(os.path.join(PD, "split.json")))
    with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as h:
        f = {k: h[k][()] for k in ("burnup_true", "count_s", "pass_index", "run_id", "pebble_id", "sensitivity_true",
                                   "net_cs137_tmpl_hpge", "net_cs134_tmpl_hpge", "live_fraction_hpge")}
    R = dict(np.load(os.path.join(PD, "t2_1_traincache2.npz")))
    R0 = float(np.median(R["n137"][R["n137"] > 0] / (R["live"] * R["cs"])[R["n137"] > 0]))
    X = feats_ns(R["n137"], R["n134"], R["pas"], R["live"], R["cs"], R0)
    ca = np.array(sp["cal"]); rng = np.random.default_rng(SEED + 1)
    ckey = f["run_id"][ca].astype(np.int64) * 100000 + f["pebble_id"][ca]
    uk, inv = np.unique(ckey, return_inverse=True)
    rng.normal(0, 0.02, len(uk))      # keep the rng stream identical to the with-s model so the same cal row is picked per pebble
    Xc = feats_ns(f["net_cs137_tmpl_hpge"][ca], f["net_cs134_tmpl_hpge"][ca], f["pass_index"][ca], f["live_fraction_hpge"][ca], f["count_s"][ca], R0)
    yc = f["burnup_true"][ca]; Xt, yt = torch.as_tensor(X), torch.as_tensor((R["y"] / YS).astype(np.float32))
    sel = {}
    for w in (128, 256):
        sel[w] = fit(w, Xt, yt, torch.as_tensor(Xc), yc)
    w = min(sel, key=lambda k: sel[k][1]); m, best, ne = sel[w]
    torch.save(dict(sd=m.state_dict(), width=w, R0=R0), os.path.join(OUT, "model_nosens.pt"))
    mu, sd = predict(m, torch.as_tensor(Xc)); score = np.abs(yc - mu) / sd
    pick = np.array([rng.choice(np.flatnonzero(inv == j)) for j in range(len(uk))])
    sc = np.sort(score[pick]); nc = len(sc); q = float(sc[min(nc - 1, int(np.ceil((nc + 1) * 0.9)) - 1)])
    json.dump(dict(conformal_q=q, n_cal_pebbles=int(nc), width=w, epochs=ne, cal_nll={str(k): v[1] for k, v in sel.items()}, R0=R0,
                   train_rows=int(len(X)), runtime_s=time.time() - t0), open(os.path.join(OUT, "fit_nosens.json"), "w"), indent=1)
    print("done", w, best, q, time.time() - t0)


if __name__ == "__main__":
    main()
