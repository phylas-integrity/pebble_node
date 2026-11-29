"""R3.3 data prep: cal-split pebbles' full histories -> spectra -> T2.1 v2 model predictions, same pipeline as T3.1 (gen.py, run.py).
Seed 31001 (T3.1 used 31000 on test). Writes posterior/r3_3/cal_preds.npz. python -m posterior.r3_3.gen_cal"""
import json, os
import h5py, numpy as np, torch
from measurement import gen_spectra as G, peaks as P
from posterior.t2_1_train import predict
from posterior.t2_1_train_v2 import feats2
from posterior.t3_1.seq import likelihood
from posterior.t3_1.gen import V2, ROOT, keys_of
torch.set_num_threads(2)
OUT = os.path.join(ROOT, "posterior", "r3_3"); SEED = 31001


def main():
    G.init_omega()
    sp = json.load(open(os.path.join(ROOT, "posterior", "split.json")))
    with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as h:
        f = {k: h[k][()] for k in ("run_id", "pebble_id")}
    ck_ = keys_of(np.array(sp["cal"]), f)
    tk = keys_of(np.array(sp["test"]), f)
    assert not (ck_ & tk)
    with h5py.File(V2, "r") as h:
        d = {k: h[k][()] for k in ("y", "run_id", "pebble", "pass_index")}
    kk = list(zip(d["run_id"].tolist(), d["pebble"].tolist()))
    sel = np.flatnonzero(np.array([x in ck_ for x in kk]))
    key = d["run_id"][sel].astype(np.int64) * 100000 + d["pebble"][sel]
    o = np.lexsort((d["pass_index"][sel], key)); sel, key = sel[o], key[o]
    pas, y = d["pass_index"][sel], d["y"][sel]
    ok = (y >= 1.0) & (y <= 200.0)
    print("cal pebbles", len(ck_), "rows", len(sel), "with estimate", int(ok.sum()), flush=True)
    uk, inv = np.unique(key, return_inverse=True)
    rng = np.random.default_rng(SEED)
    s = rng.uniform(0.85, 1.15, len(uk))[inv]; sm = s * (1 + rng.normal(0, 0.02, len(uk)))[inv]
    cool = rng.uniform(6.0, 72.0, len(sel)); cs = np.full(len(sel), 20.0)
    bg = G.default_background_cps("hpge"); idx = np.flatnonzero(ok)
    hp = np.array([G.gen_spectra_nb(y[i], cool[i], s[i], bg, cs[i], "hpge", 1024, rng) for i in idx], dtype=np.int32)
    n137, n134 = P.ml_cs137(hp, "hpge", cool[idx], nb=1024, return_cs134=True)
    live = np.array([G.mu_nb(y[i], cool[i], s[i], bg, cs[i], "hpge", 1024, G.OMEGA["hpge"])[3] for i in idx])
    ck = torch.load(os.path.join(ROOT, "posterior", "t2_1_model_v2.pt")); w = ck["width"]
    m = torch.nn.Sequential(torch.nn.Linear(6, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(),
                            torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, 2))
    m.load_state_dict(ck["sd"]); m.eval()
    kx, px, yx = key[idx], pas[idx], y[idx]
    X = feats2(n137, n134, px, sm[idx], live, cs[idx], ck["R0"])
    mu, sd = predict(m, X)
    Z = np.load(os.path.join(ROOT, "posterior", "t3_1", "t3_1_preds.npz"))
    l, vl, fb = likelihood(mu, sd, Z["prior_a"][px - 1], Z["prior_w"][px - 1])
    np.savez(os.path.join(OUT, "cal_preds.npz"), key=kx, pas=px, y=yx, mu=mu, sd=sd, l=l, varl=vl, fallback=fb, seed=SEED,
             n_pebbles=len(uk))
    print("done", len(idx), "pebbles", len(uk))


if __name__ == "__main__":
    main()
