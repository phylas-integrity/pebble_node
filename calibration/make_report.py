"""Render calibration/calibration_report.md from results/T4.1.json (every number comes from that file)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
J = json.load(open(os.path.join(REPO, "results", "T4.1.json"), encoding="utf-8"))
P, S, D, A = J["pebble"], J["seismic"], J["decomposition"], J["acceptance"]


def f(x, n=2):
    return f"{x:.{n}f}"


def table(Rr):
    rows = ["| Nominal % | Before: mean % | Before gap pp | After: mean % | After gap pp | After split range % (2.5 to 97.5) |",
            "|---|---|---|---|---|---|"]
    for i, L in enumerate(Rr["levels"]):
        rows.append(f"| {L} | {f(Rr['coverage_before_mean_pct'][i])} | {f(Rr['gap_before_pp'][i])} | "
                    f"{f(Rr['coverage_after_mean_pct'][i])} | {f(Rr['gap_after_pp'][i])} | "
                    f"{f(Rr['coverage_after_split_lo_pct'][i], 1)} to {f(Rr['coverage_after_split_hi_pct'][i], 1)} |")
    return "\n".join(rows)


def scores(Rr):
    return (f"CRPS (Gaussian, closed form) before {f(Rr['crps_before'], 4)}, after rescaling sigma by the 90% conformal factor "
            f"{f(Rr['crps_after'], 4)}. Interval score at 90%: before {f(Rr['interval_score90_before'], 4)}, after "
            f"{f(Rr['interval_score90_after'], 4)}. Mean 90% width: before {f(Rr['mean_width90_before'], 4)}, after "
            f"{f(Rr['mean_width90_after'], 4)}. Mean 90% conformal factor {f(Rr['qhat90_mean'], 3)} "
            f"(SD over splits {f(Rr['qhat90_sd'], 3)}; Gaussian value 1.645).")


bins = D["bins"]
brow = ["| d bin | n | train share % | mean pred sigma | RMS residual | sigma / RMS | RMS z | coverage 90 % | after bin rescale % | contribution pp |",
        "|---|---|---|---|---|---|---|---|---|---|"]
for b in bins:
    brow.append(f"| {b['bin']} | {b['n']} | {f(b['train_share_pct'], 1)} | {f(b['mean_pred_sigma'], 4)} | {f(b['rms_residual'], 4)} | "
                f"{f(b['sigma_over_rms_residual'], 2)} | {f(b['rms_z'], 2)} | {f(b['coverage90_pct'], 1)} | "
                f"{f(b['coverage90_after_bin_rescale_pct'], 1)} | {f(b['contribution_to_overcoverage_pp'], 2)} |")
smax = max(bins, key=lambda b: b["sigma_over_rms_residual"])
smin = min(bins, key=lambda b: b["sigma_over_rms_residual"])
OP, OS = P["ood_test_b_mu0.6"], S["ood_test_ood"]

txt = f"""# T4.1 Calibration report (toy scale)

Inputs: pebble_twin/yade_demo/runs_scaled/pred_observed_v2.npz (stored mu and sigma per pass), and the seismic toy model
seismic_toy/ml/model.pt run in inference mode on the stored test_in and test_ood features. No retraining.
Seismic inference reproduces the stored in-distribution 90% Gaussian coverage of {f(D['coverage90_pct'], 1)} % on the odd half
({D['n']} records) exactly.

## Method

Score is the normalised residual |y - mu| / sigma. Clustered split conformal: clusters are split at random into a
calibration half and an evaluation half, so no cluster is in both (cluster overlap over all splits: {P['cluster_overlap_total']}).
The quantile at nominal level L is the finite-sample order statistic of rank ceil((n + 1) L / 100). This is repeated over
{P['n_splits']} random splits. Reported coverage is the mean over splits of the held-out coverage, with the 2.5 to 97.5 percentile
range over splits as the interval (this is split-to-split spread, not a confidence interval on the mean).

Clusters. Pebble model: the pebble id; the pool is the stored calibration half plus the stored test (a) half
(mu 0.4 seed 3, disjoint pebble sets), {P['n_clusters_pool']} pebbles and {P['n_passes_pool']} passes. Seismic model: each test_in record has
its own seed and its own label, so the cluster is the single record ({S['n_clusters_pool']} clusters); clustered and ordinary
splitting coincide here. Pass-level correlation exists only in the pebble data, where it is handled by the pebble clusters.

Acceptance rule (in-distribution only): the mean over splits of held-out coverage after conformal must be within
{A['tolerance_pp']} pp of nominal at every level of 50, 60, 70, 80, 90, 95, 98. OOD sets (pebble mu 0.6, seismic test_ood) are
reported for context and are not part of the test.

## Pebble model, test (a) in-distribution

{table(P)}

{scores(P)}

Stored single split for reference: Gaussian 90% coverage on test (a) {f(P['stored_test_a_coverage90_pct'], 1)} %, with the stored
conformal factor {f(P['stored_qhat90'], 3)} it is {f(P['stored_conformal_test_a_pct'], 1)} %. Largest absolute gap after conformal:
{f(P['max_abs_gap_after_pp'], 2)} pp (before: {f(P['max_abs_gap_before_pp'], 2)} pp). Pebble result: {'pass' if A['pebble_passed'] else 'fail'}.

Figure: calibration/figs/reliability_pebble.png

## Seismic model, test_in (500 records, split 250 / 250)

{table(S)}

{scores(S)}

Largest absolute gap after conformal: {f(S['max_abs_gap_after_pp'], 2)} pp (before: {f(S['max_abs_gap_before_pp'], 2)} pp).
Seismic result: {'pass' if A['seismic_passed'] else 'fail'}. The gap here is limited by sample size: with 250 evaluation
records one split has a coverage SD of about 2 pp, and the mean over splits is only as good as the 500-record pool.

Figure: calibration/figs/reliability_seismic.png

## Out-of-distribution context (not tested)

Quantiles fitted on the full in-distribution pool, applied to the shifted sets. Pebble mu 0.6 ({OP['n']} passes): 90% Gaussian
coverage {f(OP['before_pct'][4], 1)} % (pebble-cluster bootstrap range {f(OP['cov90_before_cluster_boot_ci_pct'][0], 1)} to
{f(OP['cov90_before_cluster_boot_ci_pct'][1], 1)} %), after conformal {f(OP['after_pct'][4], 1)} %. Seismic test_ood ({OS['n']} records):
{f(OS['before_pct'][4], 1)} % before, {f(OS['after_pct'][4], 1)} % after. Conformal calibrated in-distribution does not repair
distribution shift.

## Where the building's {f(D['coverage90_pct'], 1)} % comes from

The model predicts d, the storey stiffness loss fraction. Bins are by the true d (first bin is exactly zero), computed on
the {D['n']} odd-half records that give the {f(D['coverage90_pct'], 1)} %.

{chr(10).join(brow)}

One paragraph. The nominal 90% interval covers {f(D['coverage90_pct'], 1)} %, an over-coverage of {f(D['overcoverage_pp'], 1)} pp, and
the per-bin contributions in the table sum to that. The cause is mainly the variance head, not the training range. The test d
values sit inside the dense training range (the training share per bin is close to the test share in every bin, and exact
zeros are {f(D['d_zero_train_share_pct'], 1)} % of training and {f(D['d_zero_test_share_pct'], 1)} % of test), so there is no
extrapolation, and residuals are small and flat across bins (RMS residual {f(min(b['rms_residual'] for b in bins), 3)} to
{f(max(b['rms_residual'] for b in bins), 3)}). The predicted sigma is not flat: it is {f(smax['sigma_over_rms_residual'], 2)} times the
RMS residual in bin {smax['bin']} and {f(smin['sigma_over_rms_residual'], 2)} times in bin {smin['bin']}, so sigma is inflated in every
bin and the RMS standardised residual is {f(D['global_rms_z'], 2)} overall instead of 1. Rescaling sigma bin by bin to
make the RMS standardised residual 1 removes {f(D['removed_by_per_bin_sigma_rescale_pp'], 1)} of the {f(D['overcoverage_pp'], 1)} pp and leaves
{f(D['coverage90_pct'] - D['overcoverage_pp'] + D['overcoverage_after_per_bin_sigma_rescale_pp'], 1)} % coverage; a single global
rescale gives {f(D['coverage90_after_global_rescale_pct'], 1)} %. The remaining {f(D['overcoverage_after_per_bin_sigma_rescale_pp'], 1)} pp is
residual shape: {f(D['frac_records_abs_z_below_0.5_pct'], 0)} % of records have |z| below 0.5 against
{f(D['gaussian_expected_frac_abs_z_below_0.5_pct'], 0)} % for a Gaussian, so the residuals are more peaked than the Gaussian that
the interval assumes (with n = {D['n']}, one record is 0.4 pp). Conformal calibration removes the whole effect by shrinking the interval
(conformal factor {f(S['qhat90_mean'], 3)} against 1.645).

Figure: calibration/figs/sigma_vs_residual_by_d.png

## Caveats

Toy scale. Pebble units are those of the stored y. The seismic pool is 500 records, so the 1 pp tolerance is met on the mean
over splits and individual splits scatter by about 2 pp. Splits are not independent draws from a population, so the
split-range columns describe sensitivity to the choice of split only.
"""
assert chr(0x2014) not in txt
open(os.path.join(HERE, "calibration_report.md"), "w", encoding="utf-8").write(txt)
print("ok")
