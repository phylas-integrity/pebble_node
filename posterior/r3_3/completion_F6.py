"""F6: completion numbers for R3.3 from the saved T3.1 test predictions and the cal-only rho. No retraining, no new test evaluation.
python -m posterior.r3_3.completion_F6"""
import json, os
import numpy as np
from scipy.stats import beta
from posterior.r3_3.common import NMAX, filt_equi
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D = os.path.join(ROOT, "posterior", "r3_3")
SEED = 20261104; NB = 2000


def cp(k, n, a=0.05):
    return [float(beta.ppf(a / 2, k, n - k + 1)) if k > 0 else 0.0, float(beta.ppf(1 - a / 2, k + 1, n - k)) if k < n else 1.0]


def compute():
    rho = json.load(open(os.path.join(D, "diagnosis.json")))["cal"]["rho"]
    T = np.load(os.path.join(ROOT, "posterior", "t3_1", "t3_1_preds.npz"))
    key, pas, y, mu, sd, q = T["key"], T["pas"], T["y"], T["mu"], T["sd"], float(T["q"])
    mr, vr = filt_equi(key, pas, T["l"], T["varl"], T["prior_m"], T["prior_v"], rho)
    sr = np.sqrt(vr)
    uk, inv = np.unique(key, return_inverse=True); ng = len(uk)
    cols = dict(n=np.ones(len(y)), ci=(np.abs(y - mu) <= q * sd) * 1., cr=(np.abs(y - mr) <= q * sr) * 1., wi=2 * q * sd, wr=2 * q * sr)
    names = list(cols); ix = {n: i for i, n in enumerate(names)}
    Cb = np.random.default_rng(SEED).multinomial(ng, np.ones(ng) / ng, size=NB).astype(float)
    def ci(S, fn):
        b = fn((Cb @ S).T)
        return [float(fn(S.sum(0))), [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]]
    out = {}
    for g in range(NMAX + 1):
        msk = np.ones(len(y), bool) if g == 0 else pas == g
        S = np.stack([np.bincount(inv[msk], weights=cols[n][msk], minlength=ng) for n in names], 1)
        v = lambda t, n: t[ix[n]]
        n = int(msk.sum()); k = int(cols["cr"][msk].sum())
        out["pooled" if g == 0 else "pass_%d" % g] = dict(
            n_pebble_passes=n, n_covered_refit=k,
            coverage_refit_bootstrap=ci(S, lambda t: v(t, "cr") / v(t, "n")),
            coverage_refit_clopper_pearson=[k / n, cp(k, n)],
            coverage_indep_bootstrap=ci(S, lambda t: v(t, "ci") / v(t, "n")),
            width_ratio_refit_over_indep_bootstrap=ci(S, lambda t: v(t, "wr") / v(t, "wi")))
    return dict(task="R3.3-F6", scale="toy", spectrum_model="unreconciled", source_predictions="posterior/t3_1/t3_1_preds.npz",
                refit="posterior/r3_3/common.filt_equi with cal-only rho, unchanged", rho_used=rho, conformal_q=q,
                bootstrap=dict(n=NB, seed=SEED, unit="test pebble", ci="percentile 95%"), clopper_pearson="exact 95%, treats pebble-passes as independent (they are not)",
                new_test_evaluations=0, regenerated_predictions=False, results=out)


if __name__ == "__main__":
    json.dump(compute(), open(os.path.join(D, "completion_F6.json"), "w"), indent=1)
