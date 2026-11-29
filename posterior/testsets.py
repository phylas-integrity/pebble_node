"""Shared fixed-sensitivity test sets for T2.1 / T2.2 (owner: T2.1 worker).
For each s in TEST_S: the split's test rows (held-out pebbles) keep burnup, cooling, pass, count time; spectra are regenerated with
sensitivity_true = s for every row (HPGe 1024 bins via gen_spectra_nb, NaI 256 bins via gen_spectra), same default backgrounds as build_toy.
Peak estimates: peaks.ml_cs137 template estimator (HPGe 1024 bins; NaI template column is unusable per T1.3, saved only for completeness),
plus net_all windows and net_fit_cs137 for NaI. sensitivity_measured = s*(1+N(0,0.02)), one draw per (run_id, pebble_id).
    python -m posterior.testsets     (run from repo root)
"""
import json, os
import h5py, numpy as np
from measurement import gen_spectra as G, peaks as P

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "posterior", "testsets")
TEST_S = [0.70, 0.85, 1.00, 1.15, 1.30]
CHECK_SD = 0.02
BASE_SEED = 21000


def main():
    G.init_omega()
    sp = json.load(open(os.path.join(ROOT, "posterior", "split.json")))
    te = np.array(sp["test"])
    with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as f:
        lab = {k: f[k][()][te] for k in ("burnup_true", "cooling_h", "pass_index", "run_id", "pebble_id", "count_s", "mu")}
    n = len(te)
    key = lab["run_id"].astype(np.int64) * 100000 + lab["pebble_id"]
    uk, inv = np.unique(key, return_inverse=True)
    bgh, bgn = G.default_background_cps("hpge"), G.default_background_cps("nai")
    files, seeds = [], {}
    for s in TEST_S:
        seed = BASE_SEED + int(round(s * 100))
        seeds["%.2f" % s] = seed
        rng = np.random.default_rng(seed)
        b, c, cs_ = lab["burnup_true"], lab["cooling_h"], lab["count_s"]
        hp = np.array([G.gen_spectra_nb(b[i], c[i], s, bgh, cs_[i], "hpge", 1024, rng) for i in range(n)], dtype=np.int32)
        na = np.array([G.gen_spectra(b[i], c[i], s, bgn, cs_[i], "nai", rng=rng) for i in range(n)], dtype=np.int32)
        smeas = (s * (1 + rng.normal(0, CHECK_SD, len(uk))))[inv]
        n137, n134 = P.ml_cs137(hp, "hpge", c, nb=1024, return_cs134=True)
        nn137, nn134 = P.ml_cs137(na, "nai", c, nb=256, return_cs134=True)
        nets_h, nets_n = P.net_all(hp, "hpge", 1024), P.net_all(na, "nai", 256)
        fn = os.path.join(OUT, "test_s%.2f.h5" % s)
        with h5py.File(fn, "w") as h:
            d = dict(counts_hpge=hp, counts_nai=na, net_cs137_tmpl_hpge=n137, net_cs134_tmpl_hpge=n134,
                     net_cs137_tmpl_nai=nn137, net_cs134_tmpl_nai=nn134,
                     net_cs137_662_hpge=nets_h["cs137_662"], net_cs137_662_nai=nets_n["cs137_662"],
                     sensitivity_true=np.full(n, s), sensitivity_measured=smeas, split_row=te, **lab)
            for k, v in d.items():
                h.create_dataset(k, data=v, compression="gzip" if v.ndim > 1 else None)
            h.attrs.update(seed=seed, sensitivity=s, check_source_sd=CHECK_SD, hpge_bins=1024, nai_bins=256,
                           note="NaI template columns unusable per T1.3; use HPGe tmpl. sensitivity_measured drawn once per (run_id,pebble_id).")
        files.append(os.path.relpath(fn, ROOT).replace("\\", "/"))
        print(s, n, flush=True)
    json.dump(dict(files=files, seeds=seeds, n_rows=int(n), n_pebbles=int(len(uk)), check_source_sd=CHECK_SD,
                   estimator="peaks.ml_cs137 (HPGe 1024 bins, templates at logged cooling)"),
              open(os.path.join(OUT, "READY.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
