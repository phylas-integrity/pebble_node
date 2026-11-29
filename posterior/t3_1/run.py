"""T3.1 step 2: T2.1 model on the generated spectra, prior from training pebbles, sequential filter, metrics. python -m posterior.t3_1.run"""
import json, os, collections
import h5py, numpy as np, torch
from posterior.t2_1_train import predict
from posterior.t2_1_train_v2 import feats2
from posterior.t3_1.seq import likelihood, filt, rates, NMAX
from posterior.t3_1.gen import V2, ROOT, keys_of
torch.set_num_threads(2)
PD = os.path.join(ROOT, "posterior"); OUT = os.path.join(PD, "t3_1")
BAND = (0.87, 0.93); NB = 2000; BSEED = 3101


def prior_from_train():
    sp = json.load(open(os.path.join(PD, "split.json")))
    with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5"), "r") as h:
        f = {k: h[k][()] for k in ("run_id", "pebble_id", "pass_index", "burnup_true")}
    tr = np.array(sp["train"]); trk = keys_of(tr, f)
    with h5py.File(V2, "r") as h:
        d = {k: h[k][()] for k in ("y", "run_id", "pebble", "pass_index")}
    H = collections.defaultdict(dict)
    for i in range(len(d["y"])):
        k = (int(d["run_id"][i]), int(d["pebble"][i]))
        if k in trk:
            H[k][int(d["pass_index"][i])] = float(d["y"][i])
    inc = {p: [] for p in range(1, NMAX + 1)}
    for v in H.values():
        prev = 0.0
        for p in sorted(v):
            if p <= NMAX:
                inc[p].append(v[p] - prev)
            prev = v[p]
    m = np.array([np.mean(inc[p]) for p in range(1, NMAX + 1)])
    v = np.array([np.var(inc[p], ddof=1) for p in range(1, NMAX + 1)])
    n_inc = [len(inc[p]) for p in range(1, NMAX + 1)]
    assert min(n_inc) >= 50
    a, w, n_lab = np.zeros(NMAX), np.zeros(NMAX), []
    for p in range(1, NMAX + 1):
        yy = f["burnup_true"][tr][f["pass_index"][tr] == p]
        a[p - 1], w[p - 1] = yy.mean(), yy.std(ddof=1)
        n_lab.append(len(yy))
    return dict(m=m, v=v, a=a, w=w, n_inc=n_inc, n_lab=n_lab, n_train_pebbles=len(trk))


def main():
    z = np.load(os.path.join(OUT, "t3_1_obs.npz"))
    T2 = json.load(open(os.path.join(ROOT, "results", "T2.1.json")))
    q = float(T2["fit"]["conformal_q"])
    ck = torch.load(os.path.join(PD, "t2_1_model_v2.pt"))
    w = ck["width"]
    m = torch.nn.Sequential(torch.nn.Linear(6, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(),
                            torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, 2))
    m.load_state_dict(ck["sd"]); m.eval()
    ok = z["ok"]; idx = z["idx"]
    key, pas, y = z["key"][idx], z["pas"][idx], z["y"][idx]
    X = feats2(z["n137"], z["n134"], pas, z["sm"][idx], z["live"], z["cs"][idx], ck["R0"])
    mu, sd = predict(m, X)
    pr = prior_from_train()
    l, vl, fb = likelihood(mu, sd, pr["a"][pas - 1], pr["w"][pas - 1])
    ms, vs = filt(key, pas, l, vl, pr["m"], pr["v"])
    sds = np.sqrt(vs)
    np.savez(os.path.join(OUT, "t3_1_preds.npz"), key=key, pas=pas, y=y, mu=mu, sd=sd, l=l, varl=vl, fallback=fb, mu_seq=ms, sd_seq=sds,
             q=q, prior_m=pr["m"], prior_v=pr["v"], prior_a=pr["a"], prior_w=pr["w"])
    wi, wsq = 2 * q * sd, 2 * q * sds
    cols = dict(n=np.ones(len(y)), cov_i=(np.abs(y - mu) <= q * sd) * 1.0, cov_s=(np.abs(y - ms) <= q * sds) * 1.0,
                w_i=wi, w_s=wsq, lt=(y < 160) * 1.0, ge=(y >= 160) * 1.0)
    for rule, (li, ls) in dict(lower=(mu - q * sd, ms - q * sds), mean=(mu, ms)).items():
        for tag, lo in (("i", li), ("s", ls)):
            _, fd, fr = rates(y, lo)
            cols["fd_%s_%s" % (rule, tag)], cols["fr_%s_%s" % (rule, tag)] = fd * 1.0, fr * 1.0
    names = list(cols); ix = {n: i for i, n in enumerate(names)}
    uk, inv = np.unique(key, return_inverse=True)
    S = {}
    for g in range(NMAX + 1):
        msk = np.ones(len(key), bool) if g == 0 else (pas == g)
        S[g] = np.stack([np.bincount(inv[msk], weights=cols[n][msk], minlength=len(uk)) for n in names], 1)
    C = np.random.default_rng(BSEED).multinomial(len(uk), np.ones(len(uk)) / len(uk), size=NB).astype(float)

    def stat(T, fn):
        pt = fn(T.sum(0))
        bs = fn((C @ T).T)          # each row of C @ T is one bootstrap resample's column sums
        return [float(pt), [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]]

    def g(t, n):
        return t[ix[n]]
    sg = lambda a, b: a / np.maximum(b, 1e-9)
    res = {}
    for gi in range(NMAX + 1):
        T = S[gi]; r = {}
        sel = (pas == gi) if gi else np.ones(len(pas), bool)
        r["n_pebble_passes"] = int(T[:, ix["n"]].sum())
        r["mean_sd_indep"] = float(sd[sel].mean()); r["mean_sd_seq"] = float(sds[sel].mean())
        r["width_indep"] = stat(T, lambda t: g(t, "w_i") / g(t, "n"))
        r["width_seq"] = stat(T, lambda t: g(t, "w_s") / g(t, "n"))
        r["width_ratio_seq_over_indep"] = stat(T, lambda t: g(t, "w_s") / g(t, "w_i"))
        r["coverage_indep"] = stat(T, lambda t: g(t, "cov_i") / g(t, "n"))
        r["coverage_seq"] = stat(T, lambda t: g(t, "cov_s") / g(t, "n"))
        r["coverage_seq_in_band"] = bool(BAND[0] <= r["coverage_seq"][0] <= BAND[1])
        r["coverage_indep_in_band"] = bool(BAND[0] <= r["coverage_indep"][0] <= BAND[1])
        r["n_y_lt_160"], r["n_y_ge_160"] = int(T[:, ix["lt"]].sum()), int(T[:, ix["ge"]].sum())
        for rule in ("lower", "mean"):
            for tag, nm in (("i", "indep"), ("s", "seq")):
                fd, fr = "fd_%s_%s" % (rule, tag), "fr_%s_%s" % (rule, tag)
                r["false_discharge_%s_%s" % (rule, nm)] = stat(T, lambda t: sg(g(t, fd), g(t, "lt")))
                r["false_reload_%s_%s" % (rule, nm)] = stat(T, lambda t: sg(g(t, fr), g(t, "ge")))
                r["error_rate_%s_%s" % (rule, nm)] = stat(T, lambda t: (g(t, fd) + g(t, fr)) / g(t, "n"))
            fs, fi = "fd_%s_s" % rule, "fd_%s_i" % rule
            rs, ri = "fr_%s_s" % rule, "fr_%s_i" % rule
            r["false_discharge_diff_seq_minus_indep_%s" % rule] = stat(T, lambda t: sg(g(t, fs) - g(t, fi), g(t, "lt")))
            r["false_reload_diff_seq_minus_indep_%s" % rule] = stat(T, lambda t: sg(g(t, rs) - g(t, ri), g(t, "ge")))
        res["pooled" if gi == 0 else "pass_%d" % gi] = r
    ratio_ok = res["pooled"]["width_ratio_seq_over_indep"][1][1] < 1.0
    cov_ok = all(res[k]["coverage_seq_in_band"] for k in res)
    out = dict(task="T3.1", scale="toy", lane="posterior",
               data=dict(n_test_pebbles=int(z["n_pebbles"]), n_history_rows=int(len(z["key"])), n_spectra=int(len(idx)),
                         n_rows_without_estimate_y_outside_1_200=int((~ok).sum()), seed=int(z["seed"]), design="posterior/t3_1/DESIGN.md"),
               prior=dict(inc_mean=pr["m"].tolist(), inc_var=pr["v"].tolist(), n_inc=pr["n_inc"], label_mean=pr["a"].tolist(),
                          label_sd=pr["w"].tolist(), n_label_rows=pr["n_lab"], n_train_pebbles=pr["n_train_pebbles"]),
               likelihood=dict(method="Gaussian division of T2.1 posterior by Gaussian training-label prior per pass; fallback to raw if precision < 0.5/sd^2",
                               n_fallback=int(fb.sum()), mean_varL_over_sd2=float((vl / sd ** 2).mean())),
               conformal_q=q, interval="mu +- q*sd for both independent and sequential (q from results/T2.1.json, not refitted)",
               decision_rule_primary="discharge iff 90% lower bound > 160", band=list(BAND), bootstrap=dict(n=NB, seed=BSEED, unit="test pebble"),
               results=res,
               acceptance=dict(passed=bool(ratio_ok and cov_ok), pooled_width_ratio_ci_upper_below_1=bool(ratio_ok),
                               seq_coverage_in_band_all_groups=bool(cov_ok),
                               failing_groups=[k for k in res if not res[k]["coverage_seq_in_band"]],
                               criterion="pooled width ratio CI upper < 1 and sequential coverage in [0.87,0.93] pooled and passes 1..6"),
               preds="posterior/t3_1/t3_1_preds.npz")
    json.dump(out, open(os.path.join(ROOT, "results", "T3.1.json"), "w"), indent=1)
    for k, r in res.items():
        print(k, r["n_pebble_passes"], "ratio", r["width_ratio_seq_over_indep"], "cov i/s", r["coverage_indep"][0], r["coverage_seq"][0])
    print("passed", out["acceptance"]["passed"])


if __name__ == "__main__":
    main()
