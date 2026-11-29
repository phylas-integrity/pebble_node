# TD.1 Over-coverage diagnosis of the seismic toy posterior (toy scale, report only)

## Question

The nominal 90% central Gaussian interval of the seismic MLP 23-64-64-2 covers 96.4 percent of the 250 odd-indexed test_in records (results_seismic.md). Where does the extra coverage come from? All numbers below are on that same odd half unless stated; the model is seismic_toy/ml/model.pt, untouched.

## Result in one paragraph

The predicted sigma is too large by a uniform factor. Mean predicted sigma over RMSE is 1.896 (RMS sigma over RMSE 2.135); the RMS of the standardised residual is 0.704, so a Gaussian with that scale would cover 98.0 percent, and the robust scale of the residual is smaller still (0.458; excess kurtosis 2.886, a heavy-tailed residual). The excess is not located in the undamaged records and is not set by the sensor-noise floor. It is present on the training sets (99.1 percent and 98.7 percent coverage, sigma over RMSE 2.039 and 1.926) and on val (97.0 percent), so it is a property of the fitted variance head at the early-stopping point, not of the test split. A single temperature fitted on the even half brings the odd-half coverage to 89.2 percent.

## Sigma against the empirical residual scale

| set | n | RMSE | mean sigma | sigma/RMSE (mean) | sigma/RMSE (RMS) | RMS z | robust std z | excess kurtosis z | coverage (%) |
|---|---|---|---|---|---|---|---|---|---|
| test_in odd (headline) | 250 | 0.0290 | 0.0550 | 1.896 | 2.135 | 0.704 | 0.458 | 2.89 | 96.4 |
| test_in even | 250 | 0.0269 | 0.0510 | 1.897 | 2.142 | 0.641 | 0.530 | 4.97 | 97.2 |
| test_in all | 500 | 0.0280 | 0.0530 | 1.895 | 2.138 | 0.673 | 0.492 | 3.86 | 96.8 |
| val | 300 | 0.0299 | 0.0499 | 1.668 | 1.856 | 1.186 | 0.539 | 140.32 | 97.0 |
| train k_b 1e9 | 1500 | 0.0247 | 0.0504 | 2.039 | 2.280 | 0.577 | 0.460 | 0.97 | 99.1 |
| train k_b 3e9 | 1500 | 0.0268 | 0.0516 | 1.926 | 2.185 | 0.595 | 0.497 | 1.85 | 98.7 |

By true-damage bin and by storey (odd half). Excess hits are hits minus 0.9 n; the share is the group's excess hits over the total excess hits of the half (total excess hits 16.0, from 241 hits).

| group | n | sigma/RMSE (RMS) | RMS z | coverage (%) | excess hits | share of total excess (%) |
|---|---|---|---|---|---|---|
| d bin 0 | 27 | 1.478 | 0.756 | 96.3 | 1.7 | 11 |
| d bin 0.0-0.1 | 59 | 2.054 | 0.710 | 96.6 | 3.9 | 24 |
| d bin 0.1-0.2 | 57 | 2.473 | 0.664 | 96.5 | 3.7 | 23 |
| d bin 0.2-0.3 | 48 | 2.326 | 0.546 | 100.0 | 4.8 | 30 |
| d bin 0.3-0.4 | 59 | 1.527 | 0.817 | 93.2 | 1.9 | 12 |
| storey j 0 | 27 | 1.478 | 0.756 | 96.3 | 1.7 | 11 |
| storey j 1 | 61 | 2.800 | 0.714 | 95.1 | 3.1 | 19 |
| storey j 2 | 49 | 2.078 | 0.714 | 93.9 | 1.9 | 12 |
| storey j 3 | 32 | 2.114 | 0.689 | 96.9 | 2.2 | 14 |
| storey j 4 | 44 | 2.018 | 0.597 | 100.0 | 4.4 | 27 |
| storey j 5 | 37 | 1.408 | 0.765 | 97.3 | 2.7 | 17 |

Undamaged records (d = 0, n = 27): coverage 96.3 percent, share of the excess 11 percent. With them removed the coverage is 96.4 percent. The undamaged records (n = 27 of 250) therefore do not concentrate the over-coverage (removing them leaves it unchanged); every damage bin and storey is at or above 90 percent, with the largest sigma/RMSE in the middle bins (0.1 to 0.3) and in storeys 1 to 4.

## Sensor-noise floor

Each odd record was regenerated from its seed with the sensor noise switched off (in process, seismic_toy untouched; the stored minus clean base trace has relative RMS 0.0200, the 0.02 of params.py), and the noise redrawn 30 times with seed 20261103. The spread of the network mean over those draws is the noise-induced sd of mu.

- RMS noise-induced sd of mu: 0.0106, against an RMSE of 0.0290: noise accounts for 13.5 percent of the residual mean square.
- RMS predicted sigma is 5.820 times the RMS noise sd (median per-record ratio 5.542); sigma is below the noise sd for 0.4 percent of records. Sigma is not sitting on the noise floor, it is far above it.
- An interval of mu plus or minus 1.645 noise sd covers 45.6 percent: the noise floor alone is too narrow, so the error of mu is dominated by something other than the 2 percent sensor noise (feature compression and model error).
- Undamaged versus damaged: RMS sigma 0.0387 against 0.0642; RMSE 0.0262 against 0.0294; noise sd 0.0076 against 0.0110.
Caveat: the network never saw noise-free inputs; its prediction on them has RMSE 0.0726, so the noise-free path is outside the training distribution and is used here only to define the noise draws, not as a bias estimate.

## Early stopping and the NLL fit

The training recipe was replayed with the same code, seed and thread settings (41 epochs, best epoch 16; matches the published run: True). Per-epoch ratios (mean sigma over RMSE) and 90% coverage:

| epoch | train sigma/RMSE | val sigma/RMSE | val cov (%) | test odd sigma/RMSE | test odd cov (%) | val NLL |
|---|---|---|---|---|---|---|
| 1 | 5.907 | 4.843 | 99.7 | 5.768 | 100.0 | 0.322 |
| 5 | 1.619 | 1.575 | 94.7 | 1.756 | 92.8 | -0.425 |
| 10 | 1.855 | 1.526 | 94.3 | 1.973 | 96.4 | -0.507 |
| 16 | 1.979 | 1.668 | 97.0 | 1.896 | 96.4 | -1.492 |
| 25 | 1.375 | 1.018 | 90.7 | 1.349 | 90.0 | -0.664 |
| 41 | 1.303 | 0.822 | 86.7 | 1.139 | 86.8 | 0.438 |

Sigma starts far too wide (epoch 1 ratio 5.907) and contracts as training proceeds; the saved model is the validation-NLL minimum at epoch 16, where the ratio is still 1.979 on the training data itself. Validation NLL then rises while the training NLL keeps falling, so the stop arrives before the variance head has contracted to the residual scale. At epoch 41 (what training would have produced without a patience stop at that point) the test-odd ratio is 1.139 and the coverage 86.8 percent; the test numbers in this table are diagnostic and were not used to choose anything. The dominant cause is an under-contracted variance head at the early-stopping point; on the heavy-tailed residual, the mean-square (Gaussian NLL) scale is also larger than the central scale of the residual (RMS z 0.704 against robust 0.458), which keeps the 90 percent interval wide even where the scale is matched.

## Single-temperature recalibration (fit on even, evaluate on odd)

sigma is multiplied by one scalar T fitted on the even-indexed test_in records (T4.1's split) and evaluated on the odd-indexed ones. T_nll is the NLL-optimal temperature (RMS of the even-half z); T_q90 is the 90th percentile of |z| over 1.645.

| variant | T | odd coverage (%) | bootstrap 95% CI (%) | mean 90% width | NLL | max calibration gap |
|---|---|---|---|---|---|---|
| uncalibrated | 1 | 96.4 | - | 0.181 | -1.856 | 0.232 |
| T_nll_rms_z | 0.641 | 89.2 | [85.2, 92.8] | 0.116 | -1.945 | 0.056 |
| T_q90 | 0.604 | 86.8 | [82.4, 90.8] | 0.109 | -1.929 | 0.040 |

Swap check (fit on odd, evaluate on even): T_nll 0.704 gives 93.6 percent, T_q90 0.672 gives 92.0 percent, uncalibrated 97.2 percent. The temperature that would give exactly 90 percent on the odd half is 0.672 (diagnostic). With 250 records per half, the two halves differ by several points, so the recalibrated coverage is 89.2 percent with a CI that spans the nominal 90. The recalibration narrows the interval from 0.181 to 0.116 and improves NLL.

## Limits

One trained model (one seed), 250 records per half, noise draws 30 per record, the recalibration is one scalar. The sets are simulated; no measured data. The ratio and coverage figures differ across halves by sampling noise of a few points (see the even row).
