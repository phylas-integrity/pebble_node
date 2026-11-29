# T5.1 Quantisation of the posterior MLP: coverage versus width / sigma-perturbation (toy scale)

## Question and setup

Does int8 quantisation of the 3-64-64-2 Gaussian-NLL posterior MLP erode the 90% coverage, and is there a ratio of interval width to quantisation perturbation below which coverage falls by more than 3 pp? Methods (torch.ao eager mode, fbgemm, int8): dynamic PTQ; static PTQ calibrated on exactly 1000 training samples; QAT for 10 epochs. Everything is evaluated on test (a) (mu 0.4 seed 3, odd pebble ids, 8896 passes, 1750 pebbles) with the central 90% Gaussian interval (scale 1.6449). Perturbations are RMS over test (a) of the quantised minus float prediction, in GWd/tHM, for mu and sigma separately. The ratio is the float model's mean 90% interval width divided by the RMS sigma perturbation (and, additionally, by the RMS mu perturbation). Coverage drop is float minus quantised in pp, with a 95% bootstrap CI clustered by pebble (2000 resamples).

## Decision on the brief's ambiguity (v2 plus three variants)

9 main cells = 3 models {v2 (8.6, existing MLP), r5.0 (retrained, 5), r2.4 (retrained, 2.4)} x 3 methods. A retrained 8.6 variant (r8.6x, 10k samples) is reported as 3 EXTRA cells and excluded from the main rule. The 8.6 target is met by the existing v2 MLP itself; the 5.0 and 2.4 targets are retrained by changing the observation noise only, through the same Poisson/efficiency law as post/burnup.py (v2), regenerated from the stored burnup: r5.0 uses a longer count time, r2.4 uses a longer count time and a smaller per-run efficiency spread. Retrained models use a fixed random subsample of 10000 training rows (toy rule), and the QAT fine-tune uses that same subsample for every model, v2 included.

## Achieved widths

| model | target width | achieved mean 90% width | rel. error | float coverage | mean Cs-137 counts | role |
|---|---|---|---|---|---|---|
| v2 | 8.6 | 8.628 | 0.003 | 0.8887 | 383.4 | existing v2 MLP (runs_scaled/model_observed_v2.pt), original features_v2.h5 |
| r5.0 | 5.0 | 4.956 | -0.009 | 0.9505 | 2875.9 | retrained, count time 150 s |
| r2.4 | 2.4 | 2.452 | 0.022 | 0.8901 | 9779.0 | retrained, count time 500 s and sigma_eff_run 0.02 |
| r8.6x | 8.6 | 9.186 | 0.068 | 0.9237 | 383.5 | EXTRA retrained at the v2 observation law (20 s), 10k samples |

Widths are in GWd/tHM. The achieved width of the retrained models is within the relative tolerance (0.15) of the target for all three main models.

## Main table: 9 cells (3 models x 3 methods)

| model | method | width | RMS mu pert | RMS sigma pert | width/sigma-pert | width/mu-pert | cov float | cov quant | drop (pp) | drop 95% CI (pp) |
|---|---|---|---|---|---|---|---|---|---|---|
| r2.4 | qat | 2.452 | 1.4778 | 1.1059 | 2.22 | 1.659 | 0.8901 | 0.8769 | 1.32 | [0.52, 2.16] |
| r5.0 | qat | 4.956 | 1.6817 | 1.1296 | 4.39 | 2.947 | 0.9505 | 0.9290 | 2.16 | [1.56, 2.79] |
| v2 | qat | 8.628 | 1.4256 | 0.6877 | 12.55 | 6.052 | 0.8887 | 0.8917 | -0.30 | [-0.95, 0.35] |
| r2.4 | static | 2.452 | 1.6089 | 0.0329 | 74.55 | 1.524 | 0.8901 | 0.4681 | 42.20 | [41.00, 43.34] |
| r2.4 | dynamic | 2.452 | 0.7571 | 0.0277 | 88.42 | 3.239 | 0.8901 | 0.7098 | 18.03 | [17.09, 19.07] |
| r5.0 | static | 4.956 | 1.6370 | 0.0555 | 89.31 | 3.028 | 0.9505 | 0.7226 | 22.80 | [21.88, 23.65] |
| r5.0 | dynamic | 4.956 | 0.9233 | 0.0501 | 98.89 | 5.368 | 0.9505 | 0.8487 | 10.18 | [9.49, 10.91] |
| v2 | static | 8.628 | 1.4638 | 0.0617 | 139.73 | 5.895 | 0.8887 | 0.8154 | 7.33 | [6.58, 8.12] |
| v2 | dynamic | 8.628 | 0.7872 | 0.0485 | 177.88 | 10.961 | 0.8887 | 0.8647 | 2.41 | [1.85, 2.97] |

## Extra cells (retrained 8.6 variant r8.6x, not part of the 9)

| model | method | width | RMS mu pert | RMS sigma pert | width/sigma-pert | width/mu-pert | cov float | cov quant | drop (pp) | drop 95% CI (pp) |
|---|---|---|---|---|---|---|---|---|---|---|
| r8.6x | dynamic | 9.186 | 0.8032 | 0.0553 | 165.96 | 11.436 | 0.9237 | 0.8976 | 2.61 | [2.12, 3.09] |
| r8.6x | static | 9.186 | 1.4176 | 0.0695 | 132.25 | 6.480 | 0.9237 | 0.8554 | 6.82 | [6.17, 7.49] |
| r8.6x | qat | 9.186 | 1.9056 | 0.5080 | 18.08 | 4.820 | 0.9237 | 0.9028 | 2.09 | [1.51, 2.67] |

## The rule

Across the 9 main cells, 5 show a coverage drop above 3 pp (largest drop 42.20 pp); including the extra cells, 6 of 12 (largest 42.20 pp), and the CI lower bound exceeds 3 pp in 6 of them. The cells above the line are v2/static, r5.0/dynamic, r5.0/static, r2.4/dynamic, r2.4/static, r8.6x/static.

1. **Brief's ratio (width / sigma-perturbation), all 9 cells: no single threshold exists.** Drops above 3 pp occur at ratios up to 139.73 (v2 static), while QAT cells with ratio as low as 2.22 drop by less than 3 pp. The Spearman correlation between ratio and drop is 0.392, i.e. the wrong sign. The reason is mechanical: PTQ perturbs sigma very little (RMS sigma perturbation of order 0.028 to 0.069 GWd/tHM, ratios far above 100) but perturbs mu by an RMS of 0.757 to 1.906, which is a large fraction of the interval width; QAT does the reverse (larger sigma perturbation, because the fine-tune re-fits both heads) and keeps mu and sigma consistent.

2. **Restricted to the 6 PTQ cells (dynamic, static), the ordering is monotone.** With the sigma ratio the drop exceeds 3 pp at every ratio up to 139.73 and stays below 3 pp from 177.88 upward (bracket 139.73 to 177.88). With width/mu-perturbation the bracket is 5.895 to 10.961: every PTQ cell with width/mu-pert at or below 5.895 drops by more than 3 pp, and every one at or above 10.961 drops by less. This bracket rests on 6 cells and the gap between its ends is wide; it is a bracket, not a calibrated threshold.

3. **QAT**: the largest drop over its 3 main cells is 2.16 pp, even at width/mu-pert as low as 1.659, so QAT is below the 3 pp line in every tested case. Caveat: the QAT perturbation is measured against the original float model and so includes the effect of the 10-epoch fine-tune itself, not only rounding.

4. Static PTQ is the worst method in every model (largest drops). A plausible cause, not tested here, is the single per-tensor output scale shared by the mu and log-variance outputs plus the 1,000-sample calibration range; the data show only that the mu error, not the sigma error, tracks the damage.

## Sanity reference

The earlier onnxruntime dynamic int8 run on v2 (runs_scaled/quant_results_v2.json) had a coverage change of -0.247 pp on test (a); the torch dynamic PTQ here gives a drop of 2.41 pp for the same model, which is larger. The two runs use different quantiser implementations (onnxruntime and torch.ao) and the difference was not diagnosed.

## Limits

Toy scale: one training seed per model, one calibration subsample, one test set. Widths of retrained models move by a few tenths of GWd/tHM with the training seed, so the targets are matched, not exact. A follow-up that is outside the brief and was not run: a finer sweep of perturbation size (for example weight-only 4-bit, or per-channel static output) to put more points between the two ends of the bracket.
