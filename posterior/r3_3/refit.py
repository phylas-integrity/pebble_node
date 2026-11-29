"""R3.3 steps 3-5: equicorrelated sequential update with rho from the cal split only, ONE evaluation on test. Writes results/results_R3_3 JSON.
python -m posterior.r3_3.refit"""
import json, os
import numpy as np
from posterior.r3_3.common import *
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = os.path.join(ROOT, "posterior", "r3_3")
BAND = (0.87, 0.93)
dg = json.load(open(os.path.join(D, "diagnosis.json")))
assert dg["condition_cal_ci_excludes_0"]
rho = dg["cal"]["rho"]                                    # cal only
T = np.load(os.path.join(ROOT, "posterior", "t3_1", "t3_1_preds.npz"))
key, pas, y, mu, sd, q = T["key"], T["pas"], T["y"], T["mu"], T["sd"], float(T["q"])
mr, vr = filt_equi(key, pas, T["l"], T["varl"], T["prior_m"], T["prior_v"], rho)
sr = np.sqrt(vr)
mo, so = T["mu_seq"], T["sd_seq"]
uk, inv = np.unique(key, return_inverse=True); ng = len(uk)
cols = dict(n=np.ones(len(y)), ci=(np.abs(y - mu) <= q * sd) * 1., co=(np.abs(y - mo) <= q * so) * 1., cr=(np.abs(y - mr) <= q * sr) * 1.,
            wi=2 * q * sd, wo=2 * q * so, wr=2 * q * sr)
names = list(cols); ix = {n: i for i, n in enumerate(names)}
Cb = np.random.default_rng(SEEDB).multinomial(ng, np.ones(ng) / ng, size=NB).astype(float)
def stat(S, fn):
    return [float(fn(S.sum(0))), [float(np.percentile(fn((Cb @ S).T), 2.5)), float(np.percentile(fn((Cb @ S).T), 97.5))]]
res = {}
for g in range(NMAX + 1):
    msk = np.ones(len(y), bool) if g == 0 else pas == g
    S = np.stack([np.bincount(inv[msk], weights=cols[n][msk], minlength=ng) for n in names], 1)
    gg = lambda t, n: t[ix[n]]
    r = dict(n_pebble_passes=int(msk.sum()),
             coverage_indep=stat(S, lambda t: gg(t, "ci") / gg(t, "n")),
             coverage_original_seq=stat(S, lambda t: gg(t, "co") / gg(t, "n")),
             coverage_refit=stat(S, lambda t: gg(t, "cr") / gg(t, "n")),
             width_indep=stat(S, lambda t: gg(t, "wi") / gg(t, "n")),
             width_original_seq=stat(S, lambda t: gg(t, "wo") / gg(t, "n")),
             width_refit=stat(S, lambda t: gg(t, "wr") / gg(t, "n")),
             width_ratio_original_over_indep=stat(S, lambda t: gg(t, "wo") / gg(t, "wi")),
             width_ratio_refit_over_indep=stat(S, lambda t: gg(t, "wr") / gg(t, "wi")))
    r["refit_in_band"] = bool(BAND[0] <= r["coverage_refit"][0] <= BAND[1])
    r["original_in_band"] = bool(BAND[0] <= r["coverage_original_seq"][0] <= BAND[1])
    res["pooled" if g == 0 else "pass_%d" % g] = r
fail = [k for k in res if not res[k]["refit_in_band"]]
ratio_ok = res["pooled"]["width_ratio_refit_over_indep"][1][1] < 1.0
passed = bool(not fail and ratio_ok)
out = dict(task="R3.3", scale="toy", lane="posterior", spectrum_model="toy",
           rho=dict(cal=dg["cal"]["rho"], cal_ci95=dg["cal"]["rho_ci95"], test=dg["test"]["rho"], test_ci95=dg["test"]["rho_ci95"],
                    used_in_refit=rho, estimated_on="cal only"),
           condition=dict(rule="refit only if the cal rho CI excludes 0", cal_ci_excludes_0=True, refit_run=True),
           model="filtering posterior of B_k given l_j (j<=k) with observation errors equicorrelated (rho) with variance varL_j, prior random walk of T3.1; exact Gaussian conditioning; q unchanged",
           conformal_q=q, band=list(BAND), bootstrap=dict(n=NB, seed=SEEDB, unit="test pebble"), test_evaluations=1,
           results=res,
           acceptance=dict(passed=passed, failing_groups=fail, pooled_width_ratio_ci_upper_below_1=bool(ratio_ok),
                           criterion="refit 90% coverage in [0.87, 0.93] pooled and at every pass 1-6, and pooled width ratio CI upper < 1"),
           verdict="T3.1 passed after R3.3 refit" if passed else "T3.1 failed",
           original_t3_1_failing_groups=json.load(open(os.path.join(ROOT, "results", "T3.1.json")))["acceptance"]["failing_groups"])
json.dump(out, open(os.path.join(D, "results_R3_3.json"), "w"), indent=1)
for k, r in res.items():
    print(k, r["n_pebble_passes"], "cov indep/orig/refit %.4f %.4f %.4f" % (r["coverage_indep"][0], r["coverage_original_seq"][0], r["coverage_refit"][0]),
          "ratio orig %.4f refit %.4f %s" % (r["width_ratio_original_over_indep"][0], r["width_ratio_refit_over_indep"][0], r["width_ratio_refit_over_indep"][1]))
print("fail", fail, "passed", passed)
