# TH.3: bit-flip fault injection in the fixed-point v2 MLP

Scale: toy. Model: the v2 amortised-posterior MLP of T5.2 (3-64-64-2, ReLU, 4546 parameters) in ap_fixed<12,4,AP_RND,AP_SAT>.

## Method
Type choice: smallest type in the T5.2 report that keeps calibration (first failing width is ap_fixed<10,4,AP_RND,AP_SAT>); the T5.2 report states no single recommendation. The model is emulated bit-exactly in numpy (integer arithmetic: product, accumulator, bias and result all cast to the type with round-to-nearest and saturation, as the generated hls4ml code does). Stored bits: 4416 weights and 130 biases, 12 bits each, 54552 bits in total. A fault set is k distinct bit positions drawn uniformly over all stored bits and flipped in the two's-complement code (seed 20261103, 200 sets per k).
Metric: nominal central 90% Gaussian interval (z = 1.6448536269514722) on real burnup units, as T5.2. Held-out set: test (a): mu 0.4 seed 3, odd pebble ids, 8896 passes. Threshold 0.85.

## Emulator check
Against the saved T5.2 hls4ml C-sim predictions for the same type on all 8896 held-out inputs: max absolute difference in mu 0.0, in log-variance 0.0, mismatching rows 0. Emulated no-fault coverage 0.8797, T5.2 value 0.8797.

## C-sim cross-check
Three fault sets (independent draws, seed 20261104) were pushed through a rebuilt hls4ml 1.3 C simulation (same toolchain as T5.2) and compared with the emulator on all held-out rows.

| set | k | max abs diff mu | max abs diff log-variance | mismatching rows |
|---|---|---|---|---|
| a | 1 | 0.0 | 0.0 | 0 |
| b | 8 | 0.0 | 0.0 | 0 |
| c | 128 | 0.0 | 0.0 | 0 |

## Coverage versus number of flips

| k | median | 5th percentile | 95th percentile | fraction of sets below 0.85 |
|---|---|---|---|---|
| 1 | 0.8797 | 0.5831 | 0.8829 | 0.175 |
| 2 | 0.8783 | 0.4734 | 0.8902 | 0.33 |
| 4 | 0.8594 | 0.2374 | 0.8974 | 0.47 |
| 8 | 0.6962 | 0.0155 | 0.8862 | 0.775 |
| 16 | 0.4273 | 0.0004 | 0.8672 | 0.925 |
| 32 | 0.2661 | 0.0088 | 0.7895 | 0.985 |
| 64 | 0.0603 | 0.0 | 0.4582 | 0.99 |
| 128 | 0.0203 | 0.0 | 0.3499 | 0.99 |

![coverage vs k](figs/cov_vs_k.png)

Bits to 85 percent coverage: 8 (smallest k whose median coverage is below 0.85); 5th to 95th percentile at that k: 0.0155 to 0.8862.
The no-fault coverage of this type is 0.8797, so the margin to the threshold is small before any fault.

## k = 1 split by bit position
Bit classes: sign bit 11; integer bits 8 to 10 (3 non-sign integer bits); fraction bits 0 to 7.

| class | stratified sets | median | 5th | 95th | min | fraction below 0.85 | uniform-set count | uniform-set median |
|---|---|---|---|---|---|---|---|---|
| sign | 200 | 0.8375 | 0.0884 | 0.8978 | 0.0 | 0.545 | 13 | 0.8797 |
| integer | 200 | 0.8687 | 0.3931 | 0.8981 | 0.0 | 0.44 | 55 | 0.8405 |
| fraction | 200 | 0.8797 | 0.8613 | 0.8826 | 0.7017 | 0.015 | 132 | 0.8797 |

Stratified sets draw the parameter uniformly and the bit uniformly within the class (200 per class), so the class rows have equal sample size; the uniform-set columns are the k = 1 sets of the main table split by the class of the flipped bit.

## Files
emu.py (emulator), run.py (campaign), csim.py (C-sim cross-check), analyze.py, gen_report.py, results_TH_3.json, csim_check.json, figs/cov_vs_k.png, part_*.npz (raw per-set coverage and bit positions).
