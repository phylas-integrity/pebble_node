"""T4.1 calibration report: clustered split conformal, CRPS, interval score, reliability, 96.4% decomposition.
Inference only on stored models/outputs. Run from repo root: python calibration/run_T4_1.py
"""
import importlib.util
import json
import math
import os

import h5py
import matplotlib
import numpy as np
import torch
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

torch.set_num_threads(2)
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
R = os.path.dirname(REPO)
PEB = os.path.join(R, "pebble_twin", "yade_demo", "runs_scaled")
SEI = os.path.join(R, "seismic_toy")
LEVELS = [50, 60, 70, 80, 90, 95, 98]
FINE = sorted(set(range(50, 99, 2)) | {95})
NSPLIT, SEED = 200, 20260101
ALPHA = 0.10
Z90 = float(stats.norm.ppf(0.95))


def zq(L):
    return float(stats.norm.ppf(0.5 + L / 200))


def crps_gauss(y, m, s):
    z = (y - m) / s
    return s * (z * (2 * stats.norm.cdf(z) - 1) + 2 * stats.norm.pdf(z) - 1 / math.sqrt(math.pi))


def interval_score(y, lo, hi, alpha=ALPHA):
    return (hi - lo) + (2 / alpha) * (lo - y) * (y < lo) + (2 / alpha) * (y - hi) * (y > hi)


def qfin(sc, L):
    n = len(sc)
    k = math.ceil((n + 1) * L / 100)
    s = np.sort(sc)
    return np.inf if k > n else s[k - 1]


def clustered_splits(y, m, s, cl, rng):
    """Random 50/50 cluster splits. Per-split coverage before/after (levels FINE), IS, CRPS, widths."""
    z = np.abs(y - m) / s
    uc, inv = np.unique(cl, return_inverse=True)
    nc = len(uc)
    cov_b = np.zeros((NSPLIT, len(FINE)))
    cov_a = np.zeros_like(cov_b)
    isb, isa, crb, cra, wb, wa, q90 = (np.zeros(NSPLIT) for _ in range(7))
    overlap = 0
    for i in range(NSPLIT):
        perm = rng.permutation(nc)
        incal = np.zeros(nc, bool)
        incal[perm[: nc // 2]] = True
        cal = incal[inv]
        ev = ~cal
        overlap += len(set(cl[cal]) & set(cl[ev]))
        for j, L in enumerate(FINE):
            cov_a[i, j] = np.mean(z[ev] <= qfin(z[cal], L))
            cov_b[i, j] = np.mean(z[ev] <= zq(L))
        q = qfin(z[cal], 90)
        q90[i] = q
        ye, me, se = y[ev], m[ev], s[ev]
        isb[i] = interval_score(ye, me - Z90 * se, me + Z90 * se).mean()
        isa[i] = interval_score(ye, me - q * se, me + q * se).mean()
        crb[i] = crps_gauss(ye, me, se).mean()
        cra[i] = crps_gauss(ye, me, se * q / Z90).mean()
        wb[i] = (2 * Z90 * se).mean()
        wa[i] = (2 * q * se).mean()
    return dict(cov_b=cov_b, cov_a=cov_a, is_b=isb, is_a=isa, crps_b=crb, crps_a=cra, w_b=wb, w_a=wa, q90=q90,
                overlap=overlap, n_clusters=nc)


def summarize(r):
    idx = [FINE.index(L) for L in LEVELS]
    out = {"levels": LEVELS, "n_splits": NSPLIT, "n_clusters_pool": int(r["n_clusters"]),
           "cluster_overlap_total": int(r["overlap"])}
    for k in ("b", "a"):
        c = r["cov_" + k]
        name = "before" if k == "b" else "after"
        out[f"coverage_{name}_mean_pct"] = [float(100 * c[:, i].mean()) for i in idx]
        out[f"coverage_{name}_split_lo_pct"] = [float(100 * np.percentile(c[:, i], 2.5)) for i in idx]
        out[f"coverage_{name}_split_hi_pct"] = [float(100 * np.percentile(c[:, i], 97.5)) for i in idx]
        out[f"coverage_{name}_se_of_mean_pp"] = [float(100 * c[:, i].std(ddof=1) / math.sqrt(NSPLIT)) for i in idx]
        out[f"gap_{name}_pp"] = [float(100 * c[:, i].mean() - L) for i, L in zip(idx, LEVELS)]
    out["max_abs_gap_after_pp"] = float(max(abs(g) for g in out["gap_after_pp"]))
    out["max_abs_gap_before_pp"] = float(max(abs(g) for g in out["gap_before_pp"]))
    out["interval_score90_before"] = float(r["is_b"].mean())
    out["interval_score90_after"] = float(r["is_a"].mean())
    out["crps_before"] = float(r["crps_b"].mean())
    out["crps_after"] = float(r["crps_a"].mean())
    out["mean_width90_before"] = float(r["w_b"].mean())
    out["mean_width90_after"] = float(r["w_a"].mean())
    out["qhat90_mean"] = float(r["q90"].mean())
    out["qhat90_sd"] = float(r["q90"].std(ddof=1))
    out["accept_rule_pass"] = bool(out["max_abs_gap_after_pp"] <= 1.0)
    return out


def reliability_png(path, title, r):
    fig, ax = plt.subplots(figsize=(5.6, 5.0))
    x = np.array(FINE)
    ax.plot([50, 98], [50, 98], "k--", lw=1, label="ideal")
    for k, col, lab in (("b", "tab:red", "Gaussian, before"), ("a", "tab:blue", "clustered conformal, after")):
        c = 100 * r["cov_" + k]
        ax.plot(x, c.mean(0), color=col, label=lab)
        ax.fill_between(x, np.percentile(c, 2.5, 0), np.percentile(c, 97.5, 0), color=col, alpha=0.25)
    ax.set_xlabel("Nominal coverage (%)")
    ax.set_ylabel("Empirical coverage on held-out clusters (%)")
    ax.set_title(title, fontsize=10)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.text(0.5, 0.005, "Band: 2.5 to 97.5 percentile over 200 random cluster splits", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=130)
    plt.close(fig)


def ood_cov(y, m, s, q_by_level):
    z = np.abs(y - m) / s
    return {"before_pct": [float(100 * np.mean(z <= zq(L))) for L in LEVELS],
            "after_pct": [float(100 * np.mean(z <= q_by_level[L])) for L in LEVELS],
            "n": int(len(y)), "crps": float(crps_gauss(y, m, s).mean())}


def main():
    rng = np.random.default_rng(SEED)
    res = {"task": "T4.1", "scale": "toy", "seed": SEED, "z90": Z90, "split_range_percentiles": [2.5, 97.5]}
    # ---------------- pebble
    d = np.load(os.path.join(PEB, "pred_observed_v2.npz"))
    y, m, s = d["y"], d["m"].astype(float), d["s"].astype(float)
    pool = d["cal"] | d["test_a"]
    peb = d["pebble"]
    assert len(set(peb[d["cal"]]) & set(peb[d["test_a"]])) == 0
    P = clustered_splits(y[pool], m[pool], s[pool], peb[pool], rng)
    pj = summarize(P)
    pj["n_passes_pool"] = int(pool.sum())
    ta = d["test_a"]
    zall = np.abs(y - m) / s
    pj["stored_test_a_coverage90_pct"] = float(100 * np.mean(zall[ta] <= Z90))
    pj["stored_qhat90"] = float(d["qhat"])
    pj["stored_conformal_test_a_pct"] = float(100 * np.mean(zall[ta] <= float(d["qhat"])))
    qb = {L: float(qfin(zall[pool], L)) for L in LEVELS}
    tb = d["test_b"]
    pj["ood_test_b_mu0.6"] = ood_cov(y[tb], m[tb], s[tb], qb)
    ub, ib = np.unique(peb[tb], return_inverse=True)
    hit = (zall[tb] <= Z90).astype(float)
    sums, cnt = np.bincount(ib, hit), np.bincount(ib)
    bs = []
    for _ in range(200):
        k = rng.integers(0, len(ub), len(ub))
        bs.append(sums[k].sum() / cnt[k].sum())
    pj["ood_test_b_mu0.6"]["cov90_before_cluster_boot_ci_pct"] = [float(100 * np.percentile(bs, 2.5)),
                                                                 float(100 * np.percentile(bs, 97.5))]
    res["pebble"] = pj
    # ---------------- seismic (inference with stored model)
    spec = importlib.util.spec_from_file_location("seismic_amortized", os.path.join(SEI, "ml", "seismic_amortized.py"))
    import sys
    sys.path.insert(0, os.path.join(SEI, "sim"))
    am = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(am)
    model = am.make_model(23)
    model.load_state_dict(torch.load(os.path.join(SEI, "ml", "model.pt"), map_location="cpu"))
    model.eval()
    sd = {}
    for nm in ("test_in", "test_ood"):
        X, yy, jj = am.load(nm)
        mm, ss = am.predict(model, X)
        seed = h5py.File(os.path.join(SEI, "data", nm + ".h5"), "r")["seed"][()]
        sd[nm] = (yy.astype(float), mm, ss, jj, seed)
    yi, mi, si, ji, seedi = sd["test_in"]
    odd = np.arange(1, len(yi), 2)
    rep = float(100 * np.mean(np.abs(yi[odd] - mi[odd]) / si[odd] <= Z90))
    stored = json.load(open(os.path.join(SEI, "ml", "results_seismic.json")))
    res["seismic_reproduction"] = {"reproduced_coverage90_odd_pct": rep,
                                   "stored_coverage90_odd_pct": 100 * stored["test_in"]["coverage90"],
                                   "stored_n": stored["test_in"]["n"]}
    res["seismic_reproduction"]["match"] = bool(abs(rep - res["seismic_reproduction"]["stored_coverage90_odd_pct"]) < 1e-6)
    assert res["seismic_reproduction"]["match"], res["seismic_reproduction"]
    assert len(np.unique(seedi)) == len(seedi)
    S = clustered_splits(yi, mi, si, seedi, rng)
    sj = summarize(S)
    sj["cluster_definition"] = "one record (unique seed) per cluster; 500 clusters"
    zi = np.abs(yi - mi) / si
    sj["coverage90_all500_before_pct"] = float(100 * np.mean(zi <= Z90))
    qs = {L: float(qfin(zi, L)) for L in LEVELS}
    yo, mo, so, _, _ = sd["test_ood"]
    sj["ood_test_ood"] = ood_cov(yo, mo, so, qs)
    res["seismic"] = sj
    # ---------------- decomposition of the 96.4 (odd half, n=250) by d bin
    Dbins = ((0.0, 0.0), (0.0, 0.1), (0.1, 0.2), (0.2, 0.3), (0.3, 0.4))
    ytr = np.concatenate([am.load(n)[1] for n in ("train_kb1e9", "train_kb3e9")]).astype(float)
    ye, me, se = yi[odd], mi[odd], si[odd]
    ze = (ye - me) / se
    hit = np.abs(ze) <= Z90
    tot_over = float(100 * (hit.mean() - 0.9))
    rows, contrib_total = [], 0.0
    hit_resc = np.zeros(len(ye), bool)
    for a, b in Dbins:
        sel = (ye == 0) if a == b == 0 else (ye > a) & (ye <= b)
        key = "0" if a == b == 0 else f"{a:.1f}-{b:.1f}"
        trsel = (ytr == 0) if a == b == 0 else (ytr > a) & (ytr <= b)
        if not sel.any():
            continue
        rms = float(np.sqrt(np.mean((ye[sel] - me[sel]) ** 2)))
        rsd = float(np.std(ye[sel] - me[sel], ddof=1)) if sel.sum() > 1 else float("nan")
        zrms = float(np.sqrt(np.mean(ze[sel] ** 2)))
        hr = np.abs(ye[sel] - me[sel]) <= Z90 * se[sel] * zrms
        hit_resc[sel] = hr
        w = sel.mean()
        contrib = float(100 * w * (hit[sel].mean() - 0.9))
        contrib_total += contrib
        rows.append({"bin": key, "n": int(sel.sum()), "train_share_pct": float(100 * trsel.mean()),
                     "test_share_pct": float(100 * w), "mean_pred_sigma": float(se[sel].mean()),
                     "rms_residual": rms, "residual_sd": rsd, "sigma_over_rms_residual": float(se[sel].mean() / rms),
                     "rms_z": zrms, "coverage90_pct": float(100 * hit[sel].mean()),
                     "coverage90_after_bin_rescale_pct": float(100 * hr.mean()),
                     "contribution_to_overcoverage_pp": contrib})
    over_after = float(100 * (hit_resc.mean() - 0.9))
    gz = float(np.sqrt(np.mean(ze ** 2)))
    hit_g = np.abs(ye - me) <= Z90 * se * gz
    res["decomposition"] = {
        "n": int(len(ye)), "coverage90_pct": float(100 * hit.mean()), "overcoverage_pp": tot_over,
        "sum_bin_contributions_pp": contrib_total, "bins": rows,
        "overcoverage_after_per_bin_sigma_rescale_pp": over_after,
        "removed_by_per_bin_sigma_rescale_pp": tot_over - over_after,
        "global_rms_z": gz, "coverage90_after_global_rescale_pct": float(100 * hit_g.mean()),
        "frac_records_abs_z_below_0.5_pct": float(100 * np.mean(np.abs(ze) < 0.5)),
        "gaussian_expected_frac_abs_z_below_0.5_pct": float(100 * (2 * stats.norm.cdf(0.5) - 1)),
        "d_zero_train_share_pct": float(100 * np.mean(ytr == 0)),
        "d_zero_test_share_pct": float(100 * np.mean(ye == 0))}
    # figures
    os.makedirs(os.path.join(HERE, "figs"), exist_ok=True)
    reliability_png(os.path.join(HERE, "figs", "reliability_pebble.png"), "Pebble model, test (a): mu 0.4 seed 3", P)
    reliability_png(os.path.join(HERE, "figs", "reliability_seismic.png"), "Seismic model, test_in (500 records)", S)
    fig, ax = plt.subplots(figsize=(6, 4.4))
    xs = np.arange(len(rows))
    ax.bar(xs - 0.2, [r["mean_pred_sigma"] for r in rows], 0.4, label="mean predicted sigma")
    ax.bar(xs + 0.2, [r["rms_residual"] for r in rows], 0.4, label="RMS residual")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"d {r['bin']}\n(n={r['n']})" for r in rows], fontsize=8)
    ax.set_xlabel("True stiffness loss fraction d bin")
    ax.set_ylabel("Predicted sigma vs residual (d units)")
    ax.legend()
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "figs", "sigma_vs_residual_by_d.png"), dpi=130)
    plt.close(fig)
    pa, sa = pj["max_abs_gap_after_pp"], sj["max_abs_gap_after_pp"]
    res["acceptance"] = {
        "passed": bool(pa <= 1.0 and sa <= 1.0),
        "rule": "in-distribution only; mean coverage over 200 random cluster splits after clustered conformal within 1 pp of nominal at levels 50, 60, 70, 80, 90, 95, 98",
        "pebble_max_abs_gap_pp": pa, "seismic_max_abs_gap_pp": sa, "tolerance_pp": 1.0,
        "pebble_passed": bool(pa <= 1.0), "seismic_passed": bool(sa <= 1.0)}
    json.dump(res, open(os.path.join(REPO, "results", "T4.1.json"), "w"), indent=1)
    print(json.dumps({"acc": res["acceptance"], "peb_after": pj["gap_after_pp"], "peb_before": pj["gap_before_pp"],
                      "sei_after": sj["gap_after_pp"], "sei_before": sj["gap_before_pp"],
                      "rep": res["seismic_reproduction"],
                      "dec": {k: v for k, v in res["decomposition"].items() if k != "bins"}}, indent=1))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
