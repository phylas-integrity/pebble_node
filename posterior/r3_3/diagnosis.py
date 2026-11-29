"""R3.3 step 1: between-pass correlation of standardized residuals, cal and test. Writes diagnosis.json and DIAGNOSIS.md.
Run BEFORE any refit. python -m posterior.r3_3.diagnosis"""
import json, os
import numpy as np
from math import erf, sqrt
from posterior.r3_3.common import *
from posterior.t3_1.seq import filt
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = os.path.join(ROOT, "posterior", "r3_3")
T = np.load(os.path.join(ROOT, "posterior", "t3_1", "t3_1_preds.npz")); C = np.load(os.path.join(D, "cal_preds.npz"))
q = float(T["q"]); Phi = lambda x: 0.5 * (1 + erf(x / sqrt(2)))
out = dict(task="R3.3", scale="toy", step="diagnosis", conformal_q=q, bootstrap=dict(n=NB, seed=SEEDB, unit="pebble"),
           cal_seed=int(C["seed"]), definition="rho = sum over ordered within-pebble pass pairs of z_a z_b / n_pairs, divided by mean z^2; z = (y - mu)/sd from the T2.1 per-pass prediction")
for nm, Z in (("cal", C), ("test", T)):
    z = (Z["y"] - Z["mu"]) / Z["sd"]
    rho, ci, ng = rho_with_ci(z, Z["key"])
    ms, vs = filt(Z["key"], Z["pas"], Z["l"], Z["varl"], T["prior_m"], T["prior_v"])
    sds = np.sqrt(vs); zs = (Z["y"] - ms) / sds
    rows = {}
    for k in range(1, NMAX + 1):
        s = Z["pas"] == k
        if s.sum() == 0: continue
        n_eff = k / (1 + (k - 1) * rho)
        infl = sqrt(1 + (k - 1) * rho) if k > 1 else 1.0
        rows["pass_%d" % k] = dict(n=int(s.sum()), sd_z_indep=float(z[s].std()), sd_z_seq=float(zs[s].std()),
            coverage_indep=float((np.abs(Z["y"] - Z["mu"])[s] <= q * Z["sd"][s]).mean()),
            coverage_seq_independent_update=float((np.abs(zs[s]) <= q).mean()),
            width_seq_over_indep=float(sds[s].mean() / Z["sd"][s].mean()),
            n_eff=float(n_eff), sd_inflation_implied=float(infl),
            coverage_implied_equicorrelated=float(2 * Phi(q / infl) - 1),
            coverage_gaussian_reference=float(2 * Phi(q) - 1))
    out[nm] = dict(n_pebbles=int(ng), n_pebble_passes=int(len(z)), rho=rho, rho_ci95=ci, ci_excludes_0=bool(ci[0] > 0 or ci[1] < 0),
                   mean_z=float(z.mean()), sd_z=float(z.std()), per_pass=rows)
out["condition_cal_ci_excludes_0"] = out["cal"]["ci_excludes_0"]
json.dump(out, open(os.path.join(D, "diagnosis.json"), "w"), indent=1)
L = ["# R3.3 diagnosis (written before any refit)", "",
     "rho = between-pass correlation of standardized residuals z = (y - mu)/sd of the same pebble across passes (T2.1 v2 per-pass predictions). Cluster bootstrap over pebbles, %d resamples, seed %d. Numbers: posterior/r3_3/diagnosis.json." % (NB, SEEDB), ""]
for nm in ("cal", "test"):
    d = out[nm]
    L.append("%s: %d pebbles, %d pebble-passes, rho = %.4f, 95%% CI [%.4f, %.4f], CI excludes 0: %s." % (nm, d["n_pebbles"], d["n_pebble_passes"], d["rho"], d["rho_ci95"][0], d["rho_ci95"][1], d["ci_excludes_0"]))
L += ["", "Per pass (sd_z_seq is the sd of (y - mu_seq)/sd_seq under the independent-update filter; implied coverage uses effective n = k/(1+(k-1) rho), inflation sqrt(1+(k-1) rho), at the conformal q):", "",
      "| split | pass | n | cov indep | cov seq (indep. update) | width ratio | sd z seq | n_eff | cov implied by rho |", "|---|---|---|---|---|---|---|---|---|"]
for nm in ("cal", "test"):
    for k, r in out[nm]["per_pass"].items():
        L.append("| %s | %s | %d | %.3f | %.3f | %.3f | %.3f | %.2f | %.3f |" % (nm, k[5:], r["n"], r["coverage_indep"], r["coverage_seq_independent_update"], r["width_seq_over_indep"], r["sd_z_seq"], r["n_eff"], r["coverage_implied_equicorrelated"]))
L += ["", "Condition (CONDUCTOR): refit only if the cal rho CI excludes 0. Result: %s." % ("MET, refit proceeds" if out["condition_cal_ci_excludes_0"] else "no refit: rho CI includes 0")]
open(os.path.join(D, "DIAGNOSIS.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
