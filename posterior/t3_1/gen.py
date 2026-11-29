"""T3.1 step 1: held-out pebbles' full histories -> spectra -> peaks (<= 10k spectra). python -m posterior.t3_1.gen"""
import json, os
import h5py, numpy as np
from measurement import gen_spectra as G, peaks as P
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V2 = os.path.join(os.path.dirname(ROOT), "pebble_twin", "yade_demo", "runs_scaled", "features_v2.h5")
OUT = os.path.join(ROOT, "posterior", "t3_1")
SEED = 31000


def keys_of(rows, f):
    return set(zip(f["run_id"][rows].tolist(), f["pebble_id"][rows].tolist()))


def main():
    G.init_omega()
    sp = json.load(open(os.path.join(ROOT, "posterior", "split.json")))
    with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as h:
        f = {k: h[k][()] for k in ("run_id", "pebble_id")}
    tk = keys_of(np.array(sp["test"]), f)
    with h5py.File(V2, "r") as h:
        d = {k: h[k][()] for k in ("y", "run_id", "pebble", "pass_index")}
    kk = list(zip(d["run_id"].tolist(), d["pebble"].tolist()))
    sel = np.flatnonzero(np.array([x in tk for x in kk]))
    key = d["run_id"][sel].astype(np.int64) * 100000 + d["pebble"][sel]
    o = np.lexsort((d["pass_index"][sel], key)); sel, key = sel[o], key[o]
    pas, y = d["pass_index"][sel], d["y"][sel]
    ok = (y >= 1.0) & (y <= 200.0)
    print("test pebbles", len(tk), "history rows", len(sel), "with estimate", int(ok.sum()), flush=True)
    assert ok.sum() <= 10000
    uk, inv = np.unique(key, return_inverse=True)
    rng = np.random.default_rng(SEED)
    s = rng.uniform(0.85, 1.15, len(uk))[inv]; sm = s * (1 + rng.normal(0, 0.02, len(uk)))[inv]
    cool = rng.uniform(6.0, 72.0, len(sel)); cs = np.full(len(sel), 20.0)
    bg = G.default_background_cps("hpge"); idx = np.flatnonzero(ok)
    hp = np.array([G.gen_spectra_nb(y[i], cool[i], s[i], bg, cs[i], "hpge", 1024, rng) for i in idx], dtype=np.int32)
    n137, n134 = P.ml_cs137(hp, "hpge", cool[idx], nb=1024, return_cs134=True)
    live = np.array([G.mu_nb(y[i], cool[i], s[i], bg, cs[i], "hpge", 1024, G.OMEGA["hpge"])[3] for i in idx])
    np.savez(os.path.join(OUT, "t3_1_obs.npz"), key=key, pas=pas, y=y, ok=ok, s=s, sm=sm, cool=cool, cs=cs,
             n137=n137, n134=n134, live=live, idx=idx, n_pebbles=len(uk), seed=SEED)
    print("done", len(idx))


if __name__ == "__main__":
    main()
