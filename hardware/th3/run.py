"""TH.3 fault campaign. Writes raw_cov.npz (coverage per fault set) and faultsets.json. Run: python run.py"""
import json, os, sys, time
import numpy as np
from emu import *

Z90 = 1.6448536269514722
KS = [1, 2, 4, 8, 16, 32, 64, 128]
NSET = 200
SEED = 20261103
fx = Fx(12, 4)
params = load_weights(fx)
D = np.load(os.path.join(T52, "heldout_inputs.npz"))
Z = D["Z"].astype(np.float64)
ys, ym, y = float(D["ys"]), float(D["ym"]), D["y"]


def cov(mu, lv):
    m = mu * ys + ym
    s = np.exp(0.5 * lv) * ys
    return float(np.mean((y >= m - Z90 * s) & (y <= m + Z90 * s)))


def cov_of(idx, bit):
    mu, lv = forward(fx, flip(fx, params, idx, bit), Z)
    return cov(mu, lv)


def main(tag):
    """tag: an int k from KS, or 'strat'. Writes part_<tag>.npz. One process per tag (parallel); rng seeded by [SEED, k]."""
    if tag == "strat":
        rng = np.random.default_rng([SEED, 0]); P = n_params(params); out = {}
        for name, bits in (("sign", [fx.W - 1]), ("int", list(range(fx.F, fx.W - 1))), ("frac", list(range(fx.F)))):
            cs = []
            for _ in range(NSET):
                pi = int(rng.integers(P)); b = int(rng.choice(bits))
                cs.append(cov_of([pi], [b]))
            out["strat_" + name] = np.array(cs)
        np.savez("part_strat.npz", **out)
        return
    k = int(tag); rng = np.random.default_rng([SEED, k]); NB = n_params(params) * fx.W
    cs, ss = [], []
    for _ in range(NSET):
        g = rng.choice(NB, size=k, replace=False)
        cs.append(cov_of(g // fx.W, g % fx.W)); ss.append(g.tolist())
    np.savez("part_%d.npz" % k, cov=np.array(cs), sets=np.array(ss))


if __name__ == "__main__":
    main(sys.argv[1])
