# TD.6 Quantisation sweep of the seismic building model (second domain for Study A, toy scale)

## Question and setup

Does the T5.1/T5.2 finding (fixed-point rounding of the posterior MLP erodes the 90% coverage, and the damage is set by the mu perturbation against sigma) repeat on the building model, seismic MLP 23-64-64-2? Sets: test_in odd half and test_ood. Float32 coverage: test_in 96.4 percent, test_ood 74.0 percent (RMSE 0.0290 and 0.0594). Pre-registration: seismic/td6/prereg.md, written before any fixed-point variant was evaluated.

Toolchain: hls4ml 1.3.0, Vivado backend, io_parallel, Latency, reuse 1, zig c++ C-sim (T5.2 venv). Real hls4ml conversion and bit-accurate C simulation, built the same way as T5.2; no numpy emulation was needed (emulation_used = False). The reference ap_fixed<32,12> gives test_in coverage 96.4 percent against float32 96.4 percent.

Ratio definitions (identical to T5.1): ratio_sigma = float mean 90% width / RMS sigma perturbation; ratio_mu = float mean width / RMS mu perturbation; in addition u = |mu_q - mu_f| / sigma_f per record, reported as maximum and median. Drop = float coverage minus quantised coverage in pp. The inputs are the z-scored features; |z| reaches 4.6 in test_in and 21.3 in test_ood, which the integer widths of 2 to 4 bits do not hold.

## test_in (odd half)

| type | bits | coverage (%) | bootstrap 95% CI (%) | drop (pp) | RMSE | max u | median u | ratio_sigma | ratio_mu | C2 drop | C1 band | C1p two-sided |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ap_fixed<16,6> | 16 | 80.8 | [75.6, 85.6] | 15.6 | 0.0572 | 3.19 | 0.83 | 27.8 | 4.33 | FAIL | FAIL | FAIL |
| ap_fixed<12,4> | 12 | 30.0 | [23.6, 36.0] | 66.4 | 0.1683 | 12.3 | 3.18 | 6.29 | 1.15 | FAIL | FAIL | FAIL |
| ap_fixed<10,4> | 10 | 23.6 | [18.4, 29.2] | 72.8 | 0.4661 | 41.4 | 9.05 | 1.16 | 0.396 | FAIL | FAIL | FAIL |
| ap_fixed<8,3> | 8 | 64.0 | [57.6, 70.0] | 32.4 | 0.5930 | 62.2 | 11.1 | 0.178 | 0.31 | FAIL | FAIL | FAIL |
| ap_fixed<6,2> | 6 | 89.6 | [85.6, 93.2] | 6.8 | 0.6642 | 69.6 | 10.6 | 0.281 | 0.276 | FAIL | ok | FAIL |
| ap_fixed<16,6,AP_RND,AP_SAT> | 16 | 96.0 | [93.6, 98.0] | 0.4 | 0.0287 | 0.235 | 0.0264 | 1.68e+03 | 93.3 | ok | FAIL | ok |
| ap_fixed<12,4,AP_RND,AP_SAT> | 12 | 95.2 | [92.4, 97.6] | 1.2 | 0.0292 | 1.64 | 0.278 | 353 | 12.2 | ok | FAIL | ok |
| ap_fixed<10,4,AP_RND,AP_SAT> | 10 | 88.4 | [84.4, 92.4] | 8.0 | 0.0408 | 3.39 | 0.426 | 50.1 | 6.4 | FAIL | ok | FAIL |
| ap_fixed<8,3,AP_RND,AP_SAT> | 8 | 100.0 | [100.0, 100.0] | -3.6 | 0.0642 | 6.72 | 0.737 | 2.13 | 2.99 | ok | FAIL | FAIL |
| ap_fixed<6,2,AP_RND,AP_SAT> | 6 | 100.0 | [100.0, 100.0] | -3.6 | 0.1280 | 10.4 | 1.73 | 0.576 | 1.41 | ok | FAIL | FAIL |
| ap_fixed<14,6> | 14 | 30.0 | [23.6, 36.0] | 66.4 | 0.1683 | 12.3 | 3.18 | 6.29 | 1.15 | FAIL | FAIL | FAIL |
| ap_fixed<18,6> | 18 | 96.0 | [93.6, 98.4] | 0.4 | 0.0337 | 0.871 | 0.219 | 114 | 16.9 | ok | FAIL | ok |
| ap_fixed<20,6> | 20 | 95.6 | [93.2, 98.0] | 0.8 | 0.0299 | 0.213 | 0.0548 | 465 | 66.7 | ok | FAIL | ok |
| ap_fixed<24,6> | 24 | 96.4 | [94.0, 98.4] | 0.0 | 0.0291 | 0.0148 | 0.0036 | 7.33e+03 | 1.02e+03 | ok | FAIL | ok |

## test_ood

| type | bits | coverage (%) | bootstrap 95% CI (%) | drop (pp) | RMSE | max u | median u | ratio_sigma | ratio_mu | C2 drop | C1 band | C1p two-sided |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ap_fixed<16,6> | 16 | 43.6 | [39.2, 48.0] | 30.4 | 0.0821 | 5.37e+03 | 1.64 | 26.7 | 2.34 | FAIL | FAIL | FAIL |
| ap_fixed<12,4> | 12 | 10.6 | [8.0, 13.4] | 63.4 | 0.1923 | 4.77e+04 | 6.25 | 0.0101 | 0.604 | FAIL | FAIL | FAIL |
| ap_fixed<10,4> | 10 | 1.6 | [0.6, 2.8] | 72.4 | 0.5185 | 7.28e+04 | 18 | 1.08 | 0.211 | FAIL | FAIL | FAIL |
| ap_fixed<8,3> | 8 | 26.8 | [23.0, 30.6] | 47.2 | 0.6930 | 9.4e+04 | 23.6 | 0.0522 | 0.156 | FAIL | FAIL | FAIL |
| ap_fixed<6,2> | 6 | 86.6 | [83.6, 89.6] | -12.6 | 0.7289 | 7.03e+04 | 21.4 | 0.157 | 0.149 | ok | FAIL | FAIL |
| ap_fixed<16,6,AP_RND,AP_SAT> | 16 | 73.6 | [69.6, 77.4] | 0.4 | 0.0596 | 237 | 0.0416 | 1.64e+03 | 57.5 | ok | FAIL | ok |
| ap_fixed<12,4,AP_RND,AP_SAT> | 12 | 78.0 | [74.4, 81.6] | -4.0 | 0.0452 | 2.31e+04 | 0.525 | 37.7 | 4.16 | ok | FAIL | FAIL |
| ap_fixed<10,4,AP_RND,AP_SAT> | 10 | 64.8 | [60.4, 68.8] | 9.2 | 0.0534 | 2.55e+04 | 0.665 | 33.4 | 3.01 | FAIL | FAIL | FAIL |
| ap_fixed<8,3,AP_RND,AP_SAT> | 8 | 99.4 | [98.6, 100.0] | -25.4 | 0.0721 | 3.14e+04 | 1.58 | 1.01 | 1.5 | ok | FAIL | FAIL |
| ap_fixed<6,2,AP_RND,AP_SAT> | 6 | 100.0 | [100.0, 100.0] | -26.0 | 0.1411 | 3.65e+04 | 3.88 | 0.315 | 0.692 | ok | FAIL | FAIL |
| ap_fixed<14,6> | 14 | 4.8 | [3.0, 6.8] | 69.2 | 0.1937 | 2.14e+04 | 6.25 | 6 | 0.617 | FAIL | FAIL | FAIL |
| ap_fixed<18,6> | 18 | 67.0 | [62.8, 71.0] | 7.0 | 0.0630 | 1.27e+03 | 0.418 | 110 | 9.21 | FAIL | FAIL | FAIL |
| ap_fixed<20,6> | 20 | 73.4 | [69.4, 77.2] | 0.6 | 0.0601 | 361 | 0.102 | 443 | 37.1 | ok | FAIL | ok |
| ap_fixed<24,6> | 24 | 74.0 | [70.2, 77.8] | 0.0 | 0.0594 | 21.8 | 0.00686 | 7.05e+03 | 556 | ok | FAIL | ok |

## Verdict under the pre-registered rule

- Plain ap_fixed (AP_TRN, AP_WRAP), walking from wide to narrow in the five requested widths: the first failing width on C2 is 16 bits on test_in and 16 bits on test_ood, already at ap_fixed<16,6>, the same first-failure width as T5.2 on the burnup model. In the supplementary widths the plain family recovers at 18 bits on test_in and 20 bits on both sets.
- AP_RND, AP_SAT: the first failing width on C2 is 10 bits on both sets; narrower than that coverage moves the other way (wide intervals from the saturated log-variance), so C2 alone passes degenerate types.
- C1 as written (band 87 to 93 percent) fails for every type, including the float model, because the float coverage on test_in is outside the band. It is uninformative here. C1p (two-sided, within 3 pp of float) is the operative companion rule.

## Narrowest type keeping coverage within the rule

| rule | scope | type | bits | test_in coverage (%) | test_in max u | test_in median u | test_ood coverage (%) | test_ood median u |
|---|---|---|---|---|---|---|---|---|
| C1p | test_in/all_types | ap_fixed<12,4,AP_RND,AP_SAT> | 12 | 95.2 | 1.64 | 0.278 | 78.0 | 0.525 |
| C1p | test_ood/all_types | ap_fixed<16,6,AP_RND,AP_SAT> | 16 | 96.0 | 0.235 | 0.0264 | 73.6 | 0.0416 |
| C1p | both_sets/all_types | ap_fixed<16,6,AP_RND,AP_SAT> | 16 | 96.0 | 0.235 | 0.0264 | 73.6 | 0.0416 |
| C1p | test_in/trn_wrap_family_incl_supp | ap_fixed<18,6> | 18 | 96.0 | 0.871 | 0.219 | 67.0 | 0.418 |
| C1p | test_ood/trn_wrap_family_incl_supp | ap_fixed<20,6> | 20 | 95.6 | 0.213 | 0.0548 | 73.4 | 0.102 |
| C1p | both_sets/trn_wrap_family_incl_supp | ap_fixed<20,6> | 20 | 95.6 | 0.213 | 0.0548 | 73.4 | 0.102 |
| C1p | test_in/rnd_sat | ap_fixed<12,4,AP_RND,AP_SAT> | 12 | 95.2 | 1.64 | 0.278 | 78.0 | 0.525 |
| C1p | test_ood/rnd_sat | ap_fixed<16,6,AP_RND,AP_SAT> | 16 | 96.0 | 0.235 | 0.0264 | 73.6 | 0.0416 |
| C1p | both_sets/rnd_sat | ap_fixed<16,6,AP_RND,AP_SAT> | 16 | 96.0 | 0.235 | 0.0264 | 73.6 | 0.0416 |
| C2 only | test_in/all_types | ap_fixed<6,2,AP_RND,AP_SAT> | 6 | 100.0 | 10.4 | 1.73 | 100.0 | 3.88 |
| C2 only | test_ood/all_types | ap_fixed<6,2,AP_RND,AP_SAT> | 6 | 100.0 | 10.4 | 1.73 | 100.0 | 3.88 |

The narrowest type within the rule on both sets is ap_fixed<16,6,AP_RND,AP_SAT> (16 bits): test_in coverage 96.0 percent, RMSE 0.0287, max |mu pert| / sigma 0.235 and median 0.0264. The C2-only rule (one-sided, as pre-registered) would pick the 6-bit saturating type at 100.0 percent coverage, but that type has an RMSE of 0.1280 against the float 0.0290; it covers by being wide, not by being right, which is why C1p is reported as the operative rule. On test_ood the float model is already at 74.0 percent, so coverage there is a statement about the quantiser against a mis-calibrated float baseline.

## T5.1 statements as they apply

- test_in: over 14 types, 7 drop by more than 3 pp. Spearman between ratio_sigma and the drop -0.329, between ratio_mu and the drop -0.576. Largest ratio_sigma with a drop above 3 pp: 50.1; smallest ratio_sigma above it with a drop at or below 3 pp: 114; monotone threshold exists: False. For ratio_mu: 6.4 and 12.2; monotone threshold exists: False.
- test_ood: over 14 types, 7 drop by more than 3 pp. Spearman between ratio_sigma and the drop -0.152, between ratio_mu and the drop -0.292. Largest ratio_sigma with a drop above 3 pp: 110; smallest ratio_sigma above it with a drop at or below 3 pp: 443; monotone threshold exists: False. For ratio_mu: 9.21 and 37.1; monotone threshold exists: False.

As in T5.1, no single threshold on either ratio separates passing from failing types across the whole sweep; the bracket values above are a bracket, not a calibrated threshold. A small ratio does not imply a large drop for the saturating narrow types, because they cover through inflated sigma.

## Acceptance (adapted from T5.1 and T5.2)

A1 float32 coverage reproduced to 1e-9: True; reference ap_fixed<32,12> within 0.002 of float on test_in: True; A2 all ten requested types simulated on both sets with finite perturbations: True; A3 verdict flags follow the criteria: True; A4 ratios follow their definitions: True. Passed: True. A failed calibration at a width is a result, not a failed acceptance, as in T5.2.

## Figures

figs/coverage_vs_bits.png (coverage against total bits per family and set) and figs/drop_vs_pert_over_sigma.png (coverage drop against the median |mu pert| / sigma), both generated from results_TD_6.json by analyze.py.

## Limits

One trained model, odd-half test_in records only (bootstrap intervals are wide), deterministic quantisers, the input cast to the model type inside the generated code. The model was not retrained for fixed point and the features were not rescaled to fit the narrow integer widths. Toy scale, simulated data.
