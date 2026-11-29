"""T4.2 flow-regime shift set: 2000 mu=0.6 pebble-passes from features_v2.h5, spectra generated as posterior/testsets.py.
python -m calibration.t4_2.gen_mu06"""
import os, numpy as np, h5py
from measurement import gen_spectra as G, peaks as P
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V2 = os.path.join(os.path.dirname(ROOT), "pebble_twin", "yade_demo", "runs_scaled", "features_v2.h5")
N, SEED = 2000, 40206
G.init_omega()
with h5py.File(V2, "r") as h:
    mu, y = h["mu"][()], h["y"][()]
    ok = np.flatnonzero(np.isclose(mu, 0.6) & (y >= 1) & (y <= 200))
    rng = np.random.default_rng(SEED)
    idx = np.sort(rng.choice(ok, N, replace=False))
    d = {k: h[k][()][idx] for k in ("y", "run_id", "pebble", "pass_index", "mu")}
with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as f:
    assert set(np.unique(f["mu"][()]).round(2)) == {0.2, 0.4}
b = d["y"]; cool = rng.uniform(6, 72, N); cs_ = np.full(N, 20.0)
key = d["run_id"].astype(np.int64) * 100000 + d["pebble"]
uk, inv = np.unique(key, return_inverse=True)
s = rng.uniform(0.85, 1.15, len(uk))[inv]; sm = s * (1 + rng.normal(0, 0.02, len(uk)))[inv]
bg = G.default_background_cps("hpge")
hp = np.array([G.gen_spectra_nb(b[i], cool[i], s[i], bg, cs_[i], "hpge", 1024, rng) for i in range(N)], dtype=np.int32)
n137, n134 = P.ml_cs137(hp, "hpge", cool, nb=1024, return_cs134=True)
live = np.array([G.mu_nb(b[i], cool[i], s[i], bg, cs_[i], "hpge", 1024, G.OMEGA["hpge"])[3] for i in range(N)])
np.savez(os.path.join(ROOT, "calibration", "t4_2", "mu06_set.npz"), burnup_true=b, key=key, run_id=d["run_id"], pass_index=d["pass_index"],
         cooling_h=cool, count_s=cs_, sensitivity_true=s, sensitivity_measured=sm, live_fraction_hpge=live, n137=n137, n134=n134,
         mu=d["mu"], n_pebbles=len(uk), seed=SEED)
print("done", N, len(uk), np.unique(d["run_id"]))
