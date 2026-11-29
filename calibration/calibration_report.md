# T4.1 Calibration report (toy scale)

Inputs: pebble_twin/yade_demo/runs_scaled/pred_observed_v2.npz (stored mu and sigma per pass), and the seismic toy model
seismic_toy/ml/model.pt run in inference mode on the stored test_in and test_ood features. No retraining.
Seismic inference reproduces the stored in-distribution 90% Gaussian coverage of 96.4 % on the odd half
(250 records) exactly.

## Method

Score is the normalised residual |y - mu| / sigma. Clustered split conformal: clusters are split at random into a
calibration half and an evaluation half, so no cluster is in both (cluster overlap over all splits: 0).
The quantile at nominal level L is the finite-sample order statistic of rank ceil((n + 1) L / 100). This is repeated over
200 random splits. Reported coverage is the mean over splits of the held-out coverage, with the 2.5 to 97.5 percentile
range over splits as the interval (this is split-to-split spread, not a confidence interval on the mean).

Clusters. Pebble model: the pebble id; the pool is the stored calibration half plus the stored test (a) half
(mu 0.4 seed 3, disjoint pebble sets), 3500 pebbles and 17777 passes. Seismic model: each test_in record has
its own seed and its own label, so the cluster is the single record (500 clusters); clustered and ordinary
splitting coincide here. Pass-level correlation exists only in the pebble data, where it is handled by the pebble clusters.

Acceptance rule (in-distribution only): the mean over splits of held-out coverage after conformal must be within
1.0 pp of nominal at every level of 50, 60, 70, 80, 90, 95, 98. OOD sets (pebble mu 0.6, seismic test_ood) are
reported for context and are not part of the test.

## Pebble model, test (a) in-distribution

| Nominal % | Before: mean % | Before gap pp | After: mean % | After gap pp | After split range % (2.5 to 97.5) |
|---|---|---|---|---|---|
| 50 | 48.49 | -1.51 | 50.11 | 0.11 | 48.6 to 51.5 |
| 60 | 58.08 | -1.92 | 60.09 | 0.09 | 58.6 to 61.5 |
| 70 | 68.33 | -1.67 | 70.08 | 0.08 | 68.6 to 71.2 |
| 80 | 78.45 | -1.55 | 80.01 | 0.01 | 78.8 to 81.2 |
| 90 | 88.84 | -1.16 | 90.00 | 0.00 | 89.1 to 90.9 |
| 95 | 94.33 | -0.67 | 95.02 | 0.02 | 94.3 to 95.6 |
| 98 | 97.61 | -0.39 | 98.01 | 0.01 | 97.6 to 98.4 |

CRPS (Gaussian, closed form) before 1.5356, after rescaling sigma by the 90% conformal factor 1.5351. Interval score at 90%: before 11.2059, after 11.1894. Mean 90% width: before 8.6363, after 8.9042. Mean 90% conformal factor 1.696 (SD over splits 0.010; Gaussian value 1.645).

Stored single split for reference: Gaussian 90% coverage on test (a) 88.9 %, with the stored
conformal factor 1.699 it is 90.1 %. Largest absolute gap after conformal:
0.11 pp (before: 1.92 pp). Pebble result: pass.

Figure: calibration/figs/reliability_pebble.png

## Seismic model, test_in (500 records, split 250 / 250)

| Nominal % | Before: mean % | Before gap pp | After: mean % | After gap pp | After split range % (2.5 to 97.5) |
|---|---|---|---|---|---|
| 50 | 74.54 | 24.54 | 50.16 | 0.16 | 42.0 to 58.0 |
| 60 | 86.21 | 26.21 | 60.15 | 0.15 | 52.0 to 68.8 |
| 70 | 89.58 | 19.58 | 70.48 | 0.48 | 63.2 to 77.2 |
| 80 | 94.47 | 14.47 | 80.76 | 0.76 | 73.2 to 87.2 |
| 90 | 96.80 | 6.80 | 90.43 | 0.43 | 84.0 to 94.8 |
| 95 | 98.39 | 3.39 | 95.26 | 0.26 | 90.8 to 98.4 |
| 98 | 99.40 | 1.40 | 97.96 | -0.04 | 94.8 to 99.6 |

CRPS (Gaussian, closed form) before 0.0182, after rescaling sigma by the 90% conformal factor 0.0162. Interval score at 90%: before 0.1812, after 0.1401. Mean 90% width: before 0.1739, after 0.1129. Mean 90% conformal factor 1.068 (SD over splits 0.061; Gaussian value 1.645).

Largest absolute gap after conformal: 0.76 pp (before: 26.21 pp).
Seismic result: pass. The gap here is limited by sample size: with 250 evaluation
records one split has a coverage SD of about 2 pp, and the mean over splits is only as good as the 500-record pool.

Figure: calibration/figs/reliability_seismic.png

## Out-of-distribution context (not tested)

Quantiles fitted on the full in-distribution pool, applied to the shifted sets. Pebble mu 0.6 (58354 passes): 90% Gaussian
coverage 60.7 % (pebble-cluster bootstrap range 60.4 to
61.0 %), after conformal 61.8 %. Seismic test_ood (500 records):
74.0 % before, 55.4 % after. Conformal calibrated in-distribution does not repair
distribution shift.

## Where the building's 96.4 % comes from

The model predicts d, the storey stiffness loss fraction. Bins are by the true d (first bin is exactly zero), computed on
the 250 odd-half records that give the 96.4 %.

| d bin | n | train share % | mean pred sigma | RMS residual | sigma / RMS | RMS z | coverage 90 % | after bin rescale % | contribution pp |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 27 | 14.8 | 0.0354 | 0.0262 | 1.35 | 0.76 | 96.3 | 92.6 | 0.68 |
| 0.0-0.1 | 59 | 21.3 | 0.0515 | 0.0269 | 1.92 | 0.71 | 96.6 | 91.5 | 1.56 |
| 0.1-0.2 | 57 | 20.4 | 0.0792 | 0.0348 | 2.28 | 0.66 | 96.5 | 89.5 | 1.48 |
| 0.2-0.3 | 48 | 21.2 | 0.0644 | 0.0297 | 2.17 | 0.55 | 100.0 | 89.6 | 1.92 |
| 0.3-0.4 | 59 | 22.2 | 0.0365 | 0.0254 | 1.44 | 0.82 | 93.2 | 93.2 | 0.76 |

One paragraph. The nominal 90% interval covers 96.4 %, an over-coverage of 6.4 pp, and
the per-bin contributions in the table sum to that. The cause is mainly the variance head, not the training range. The test d
values sit inside the dense training range (the training share per bin is close to the test share in every bin, and exact
zeros are 14.8 % of training and 10.8 % of test), so there is no
extrapolation, and residuals are small and flat across bins (RMS residual 0.025 to
0.035). The predicted sigma is not flat: it is 2.28 times the
RMS residual in bin 0.1-0.2 and 1.35 times in bin 0, so sigma is inflated in every
bin and the RMS standardised residual is 0.70 overall instead of 1. Rescaling sigma bin by bin to
make the RMS standardised residual 1 removes 5.2 of the 6.4 pp and leaves
91.2 % coverage; a single global
rescale gives 91.2 %. The remaining 1.2 pp is
residual shape: 62 % of records have |z| below 0.5 against
38 % for a Gaussian, so the residuals are more peaked than the Gaussian that
the interval assumes (with n = 250, one record is 0.4 pp). Conformal calibration removes the whole effect by shrinking the interval
(conformal factor 1.068 against 1.645).

Figure: calibration/figs/sigma_vs_residual_by_d.png

## Caveats

Toy scale. Pebble units are those of the stored y. The seismic pool is 500 records, so the 1 pp tolerance is met on the mean
over splits and individual splits scatter by about 2 pp. Splits are not independent draws from a population, so the
split-range columns describe sensitivity to the choice of split only.
