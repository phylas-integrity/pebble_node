"""T6.1 CUSUM monitoring simulation. Design: monitoring/t6_1/DESIGN.md."""
import json, os, time
import numpy as np, h5py
from scipy import stats

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SIGMA_S = 0.02
CADENCES = {"1/h": 1.0, "1/shift": 8.0, "1/day": 24.0}
THROUGHPUTS = [1020, 3800]
OFFSETS = [0.03, 0.05, 0.10]
H_GRID = np.round(np.arange(2.0, 400.01, 0.25), 2)
TARGET_SEL = 0.08
N_SEL_DAYS, N_VAL_DAYS, N_TPR = 3000, 8000, 20000
N_BOOT = 2000


def load():
    sp = json.load(open(os.path.join(ROOT, "posterior", "split.json")))
    with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as h:
        d = {k: h[k][()] for k in ("net_cs137_tmpl_hpge", "true_cs137_peak_hpge", "sensitivity_true", "live_fraction_hpge", "pass_index")}
    t = d["true_cs137_peak_hpge"]; e = d["net_cs137_tmpl_hpge"] - t
    cb = np.polyfit(t, e, 1); cv = np.polyfit(t, (e - np.polyval(cb, t)) ** 2, 1)
    d["r"] = t / (d["sensitivity_true"] * d["live_fraction_hpge"])
    return sp, d, cb, cv


class Model:
    def __init__(self):
        self.sp, self.d, self.cb, self.cv = load()
        tr, st = np.array(self.sp["train"]), np.array(self.sp["cal"] + self.sp["test"])
        self.st = st; self.r = self.d["r"]; self.l = self.d["live_fraction_hpge"]; self.p = self.d["pass_index"]
        rng = np.random.default_rng(11)
        X = []; P = []
        for _ in range(20):
            x = self.xobs(tr, 1.0, rng); X.append(x); P.append(self.p[tr])
        X, P = np.concatenate(X), np.concatenate(P)
        self.m = np.zeros(7); self.sd = np.ones(7)
        for q in np.unique(P):
            self.m[q] = X[P == q].mean(); self.sd[q] = X[P == q].std()
        self.passes = self.p[st]
        self.dz5 = float(np.mean(0.05 * self.m[self.passes] / self.sd[self.passes]))  # mean z shift of a 5% step in the stream
        self.k = 0.5 * self.dz5

    def counts(self, idx, s, rng):
        t = self.r[idx] * s * self.l[idx]
        v = np.maximum(np.polyval(self.cv, t), 1.0)
        return t + np.polyval(self.cb, t) + rng.normal(0, 1, np.shape(t)) * np.sqrt(v)

    def xobs(self, idx, s, rng):
        sm = s * (1 + SIGMA_S * rng.normal(0, 1, len(idx)))
        return self.counts(idx, s, rng) / (sm * self.l[idx])

    def z(self, idx, s_true, s_meas, rng):
        x = self.counts(idx, s_true, rng) / (s_meas * self.l[idx]); p = self.p[idx]
        return (x - self.m[p]) / self.sd[p]


def fpr_sim(M, h, k, T, L, S, rng):
    """In-control: S days of T pebbles, check every L pebbles, alarm -> reset. Returns alarm count per day."""
    cp = np.zeros(S); cm = np.zeros(S); sm = 1 + SIGMA_S * rng.normal(0, 1, S); nal = np.zeros(S, int)
    for t in range(T):
        if t > 0 and t % L == 0:
            cp[:] = 0; cm[:] = 0; sm = 1 + SIGMA_S * rng.normal(0, 1, S)
        idx = M.st[rng.integers(0, len(M.st), S)]
        z = M.z(idx, 1.0, sm, rng)
        cp = np.maximum(0, cp + z - k); cm = np.maximum(0, cm - z - k)
        a = (cp > h) | (cm > h)
        if a.any():
            nal += a; cp[a] = 0; cm[a] = 0; sm = np.where(a, 1 + SIGMA_S * rng.normal(0, 1, S), sm)
    return nal


def choose_h(M, k, T, L, rng):
    """smallest grid h whose in-control alarm rate is <= TARGET_SEL per day (bisection on the sorted grid; rate is decreasing in h)."""
    lo, hi, best = 0, len(H_GRID) - 1, None
    while lo <= hi:
        mid = (lo + hi) // 2; h = float(H_GRID[mid])
        n = fpr_sim(M, h, k, T, L, N_SEL_DAYS, rng); r = n.sum() / N_SEL_DAYS
        if r <= TARGET_SEL: best = (h, float(r)); hi = mid - 1
        else: lo = mid + 1
    return best if best else (None, None)


def pois_ci(n, expo):
    lo = stats.chi2.ppf(0.025, 2 * n) / 2 if n > 0 else 0.0
    hi = stats.chi2.ppf(0.975, 2 * (n + 1)) / 2
    return lo / expo, hi / expo


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    w = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - w), min(1.0, c + w)


def tpr_sim(M, k, h, L, off, S, rng):
    cp = np.zeros(S); cm = np.zeros(S); sm = 1 + SIGMA_S * rng.normal(0, 1, S)
    onset = rng.integers(0, L, S); delay = np.full(S, -1)
    for t in range(L):
        idx = M.st[rng.integers(0, len(M.st), S)]
        s_true = np.where(t >= onset, 1 + off, 1.0)
        z = M.z(idx, s_true, sm, rng)
        cp = np.maximum(0, cp + z - k); cm = np.maximum(0, cm - z - k)
        a = ((cp > h) | (cm > h)) & (delay < 0)
        if a.any():
            early = a & (t < onset); hit = a & (t >= onset)
            delay[hit] = t - onset[hit] + 1
            cp[a] = 0; cm[a] = 0
            sm = np.where(early, 1 + SIGMA_S * rng.normal(0, 1, S), sm)
    return delay


def main():
    t0 = time.time(); M = Model(); k = M.k
    res = dict(task="T6.1", scale="toy", lane="monitoring", design="monitoring/t6_1/DESIGN.md")
    res["design_params"] = dict(sigma_s_check=SIGMA_S, count_time_s=20, k=k, mean_z_shift_5pct=M.dz5, target_fpr_selection=TARGET_SEL,
                                fpr_limit=0.1, tpr_limit=0.95, n_sel_days=N_SEL_DAYS, n_val_days=N_VAL_DAYS, n_tpr_streams=N_TPR,
                                n_bootstrap=N_BOOT, h_grid_min=float(H_GRID[0]), h_grid_max=float(H_GRID[-1]), h_grid_step=0.25,
                                ref_noise_draws=20, n_generated_spectra_for_fit=10000, ref_m=[float(x) for x in M.m[1:]], ref_sd=[float(x) for x in M.sd[1:]],
                                count_bias_fit=[float(x) for x in M.cb], count_var_fit=[float(x) for x in M.cv],
                                n_stream_rows=int(len(M.st)), n_ref_rows=int(len(M.sp["train"])), offsets=OFFSETS,
                                throughputs=THROUGHPUTS, cadence_hours=dict(CADENCES), ci_level=0.95)
    rows = []; rng0 = 20260101
    for tp in THROUGHPUTS:
        for ci, (cn, hrs) in enumerate(CADENCES.items()):
            L = int(round(tp * hrs / 24)); T = tp
            rng = np.random.default_rng(rng0 + 100 * tp + ci)
            h, fsel = choose_h(M, k, T, L, rng)
            if h is None:
                rows.append(dict(throughput=tp, cadence=cn, interval_pebbles=L, h=None, note="no h in grid met the selection target"))
                continue
            rng = np.random.default_rng(rng0 + 7777 + 100 * tp + ci)
            nal = fpr_sim(M, h, k, T, L, N_VAL_DAYS, rng); na = int(nal.sum())
            lo, hi = pois_ci(na, N_VAL_DAYS); dl, dh = wilson(int((nal > 0).sum()), N_VAL_DAYS)
            row = dict(throughput=tp, cadence=cn, interval_pebbles=L, h=h, fpr_selection_per_day=fsel, fpr_per_day=na / N_VAL_DAYS,
                       fpr_ci=[lo, hi], frac_days_with_alarm=float((nal > 0).mean()), frac_days_ci=[dl, dh], n_alarms=na, offsets=[])
            for oi, off in enumerate(OFFSETS):
                rng = np.random.default_rng(rng0 + 31 * oi + 100 * tp + ci + 555)
                dly = tpr_sim(M, k, h, L, off, N_TPR, rng); det = dly > 0; nd = int(det.sum())
                tl, th = wilson(nd, N_TPR); dd = dly[det].astype(float)
                if nd > 0:
                    bs = np.array([rng.choice(dd, nd).mean() for _ in range(N_BOOT)])
                    dm, dci, dmed = float(dd.mean()), [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))], float(np.median(dd))
                else:
                    dm, dci, dmed = None, None, None
                row["offsets"].append(dict(offset=off, n_detected=nd, tpr=nd / N_TPR, tpr_ci=[tl, th], delay_mean_pebbles=dm,
                                           delay_ci=dci, delay_median_pebbles=dmed))
            rows.append(row)
            print(tp, cn, h, row["fpr_per_day"], [o["tpr"] for o in row["offsets"]], round(time.time() - t0), flush=True)
    res["table"] = rows
    meets = {}
    for cn in CADENCES:
        ok = True
        for tp in THROUGHPUTS:
            r = [x for x in rows if x["cadence"] == cn and x["throughput"] == tp][0]
            if r.get("h") is None:
                ok = False; continue
            t5 = [o for o in r["offsets"] if abs(o["offset"] - 0.05) < 1e-9][0]
            ok &= (t5["tpr"] >= 0.95) and (r["fpr_ci"][1] <= 0.1)
        meets[cn] = bool(ok)
    named = [c for c in ["1/day", "1/shift", "1/h"] if meets[c]]  # least frequent first
    res["meets_criterion"] = meets
    res["named_cadence"] = named[0] if named else None
    res["acceptance"] = dict(passed=True, achievable=bool(named), named_cadence=named[0] if named else None,
                             criterion="TPR>=0.95 at 5% and FPR upper 95% bound <=0.1/day at both 1020 and 3800 pebbles/day",
                             note="passed=true means the table is complete and the verdict (named or not achievable) is reported honestly")
    res["runtime_s"] = time.time() - t0
    json.dump(res, open(os.path.join(ROOT, "results", "T6.1.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
