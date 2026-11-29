# T4.2 design (written before any evaluation)

Question: how do coverage, 90% interval width and NLL of the T2.1 attempt-2 posterior degrade under injected sensitivity offsets, and what does the sensitivity input buy?

Offsets -30, -15, 0, +15, +30 percent correspond to sensitivity 0.70, 0.85, 1.00, 1.15, 1.30 on the shared sets posterior/testsets/test_s*.h5 (2,071 held-out rows each). Training covered s in [0.85, 1.15], so +/-30 percent is extrapolation.

Models
- WITH: T2.1 attempt 2 as is (posterior/t2_1_model_v2.pt, conformal q from posterior/t2_1_fit_v2.json). Its predictions are read from posterior/t2_1_preds_v2/ without refitting. Inputs: arcsinh of sensitivity-corrected Cs-137 and Cs-134 rates, 1/sqrt(counts), pass, s_meas.
- WITHOUT (baseline, fixed before evaluating): same MLP architecture (width chosen from {128, 256} by cal NLL), same optimiser and early stopping, same augmented training data (posterior/t2_1_traincache2.npz: train rows of split.json, K=6 regenerations, s ~ U[0.85, 1.15] per pebble, 2% check noise), same cal rows and same conformal procedure (one random cal row per pebble, 90% quantile of |y-mu|/sd). The only change: the s_meas input is removed and the rates are raw, n/(live*count_s*R0), with no division by s_meas. Inputs (5): arcsinh(raw rate 137), arcsinh(raw rate 134), 1/sqrt(n137), 1/sqrt(n134), pass/10. The model cannot correct for sensitivity. Trained once, evaluated once.

Metrics at each level: empirical coverage of the conformal 90% interval (mu +/- q*sd), mean interval width (2*q*sd, GWd/tHM), mean Gaussian NLL (nats per row, burnup in GWd/tHM). CI: 95 percent pebble-cluster bootstrap (clusters = (run_id, pebble_id)), 1000 resamples, on the ratio statistics (coverage and width and NLL are means over rows of resampled clusters).

Flow-regime shift: features_v2.h5 rows with mu = 0.6 (runs 6, 7, 8). Training used toy rows drawn from mu 0.2 and 0.4 only (measurement/spectra_toy.h5 mu in {0.2, 0.4}; checked). Sample 2,000 pebble-passes (seeded) with 1 <= y <= 200 GWd/tHM (the T1.1 validity range used by build_toy), cooling ~ U[6, 72] h, count 20 s, s per pebble ~ U[0.85, 1.15], s_meas = s*(1+N(0,0.02)), spectra via gen_spectra_nb HPGe 1024 bins and peaks.ml_cs137 exactly as posterior/testsets.py. Both models evaluated with the conformal q learned on the mu 0.2/0.4 cal rows (no recalibration). The same three metrics with CIs are reported, plus the same metrics on the mu 0.2/0.4 reference at s=1.00 from the test set.
