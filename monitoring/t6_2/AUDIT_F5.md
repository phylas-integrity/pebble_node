# F5 audit: what did the sensitivity step move? (toy scale, spectrum model unreconciled)

## Answer

Moved: true sensitivity only, in both T6.1 and T6.2; s_meas was never stepped. Rerun needed: false. The stored T6.1 and T6.2 sensitivity-fault rows already are the true-only step with s_meas unchanged; a rerun is the same computation.

## Code references

- t61_true_step: monitoring/t6_1/sim.py:101 (s_true = where(t >= onset, 1+off, 1)), used to generate counts at sim.py:44-47 and :54
- t61_s_meas: monitoring/t6_1/sim.py:97 (sm drawn once per interval, 2 percent check-source error), passed unchanged at :102; redrawn only after a pre-onset alarm reset (:109)
- t61_statistic: monitoring/t6_1/sim.py:54 x = counts(idx, s_true)/(s_meas*live)
- t62_true_step: monitoring/t6_2/sim.py:96 (s = where(on, 1+off, 1)) scales t7 and t4 at sim.py:57
- t62_s_meas: not present: Model.ratio (sim.py:55-62) and Model.z (:64-66) take no s_meas; ratio is n134/n137 (sim.py:62)
- t62_design: monitoring/t6_2/DESIGN.md statistic section: s_meas is not used by the statistic

## Checks run

- T6.1 instrumented run (4000 streams, interval 42 pebbles, offset 0.10): true sensitivity stepped at onset = true; s_meas changes after onset = 0; s_meas changes before onset (early-alarm check-source redraw, independent of the fault) = 2.
- T6.2: the ratio code uses s_meas = false. A 10 percent true step changes the per-pebble ratio by a median of 0.0038 in log units, which comes from the additive count bias terms only, not from a sensitivity response.
- Bit-exact reproduction of the stored 1/day rows (same seeds and thresholds) for both throughputs and all three offsets, T6.1 and T6.2: all identical = true.

## True-only step results (these are the stored rows; the rerun is the same computation)

### T6.2 Cs-134/Cs-137 ratio

| throughput/day | cadence | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |
|---|---|---|---|---|---|---|
| 1020 | 1/h | 16.25 | 0.0759 [0.0700, 0.0822] | 0.03 | 0.003 [0.002, 0.003] | 16.5 [13.3, 19.7] |
| 1020 | 1/h | 16.25 | 0.0759 [0.0700, 0.0822] | 0.05 | 0.003 [0.002, 0.004] | 18.7 [15.5, 21.6] |
| 1020 | 1/h | 16.25 | 0.0759 [0.0700, 0.0822] | 0.10 | 0.003 [0.002, 0.004] | 18.0 [15.5, 20.7] |
| 1020 | 1/shift | 29.00 | 0.0775 [0.0715, 0.0838] | 0.03 | 0.019 [0.018, 0.021] | 136.5 [127.8, 145.1] |
| 1020 | 1/shift | 29.00 | 0.0775 [0.0715, 0.0838] | 0.05 | 0.021 [0.019, 0.023] | 137.0 [128.8, 145.0] |
| 1020 | 1/shift | 29.00 | 0.0775 [0.0715, 0.0838] | 0.10 | 0.021 [0.019, 0.023] | 147.3 [138.7, 155.4] |
| 1020 | 1/day | 33.00 | 0.0780 [0.0720, 0.0844] | 0.03 | 0.052 [0.049, 0.055] | 369.2 [354.8, 384.2] |
| 1020 | 1/day | 33.00 | 0.0780 [0.0720, 0.0844] | 0.05 | 0.054 [0.051, 0.057] | 363.8 [349.2, 378.4] |
| 1020 | 1/day | 33.00 | 0.0780 [0.0720, 0.0844] | 0.10 | 0.059 [0.056, 0.062] | 365.6 [351.6, 379.1] |
| 3800 | 1/h | 28.50 | 0.0816 [0.0755, 0.0881] | 0.03 | 0.003 [0.002, 0.004] | 64.4 [54.4, 74.8] |
| 3800 | 1/h | 28.50 | 0.0816 [0.0755, 0.0881] | 0.05 | 0.003 [0.002, 0.004] | 65.1 [54.1, 76.9] |
| 3800 | 1/h | 28.50 | 0.0816 [0.0755, 0.0881] | 0.10 | 0.003 [0.003, 0.004] | 69.5 [59.2, 80.4] |
| 3800 | 1/shift | 41.50 | 0.0829 [0.0767, 0.0894] | 0.03 | 0.017 [0.015, 0.019] | 457.5 [422.8, 491.2] |
| 3800 | 1/shift | 41.50 | 0.0829 [0.0767, 0.0894] | 0.05 | 0.021 [0.019, 0.023] | 456.0 [426.8, 484.9] |
| 3800 | 1/shift | 41.50 | 0.0829 [0.0767, 0.0894] | 0.10 | 0.023 [0.021, 0.026] | 466.3 [440.5, 492.5] |
| 3800 | 1/day | 43.75 | 0.0809 [0.0748, 0.0874] | 0.03 | 0.050 [0.047, 0.053] | 1261.4 [1208.6, 1315.4] |
| 3800 | 1/day | 43.75 | 0.0809 [0.0748, 0.0874] | 0.05 | 0.054 [0.051, 0.057] | 1254.0 [1206.5, 1302.3] |
| 3800 | 1/day | 43.75 | 0.0809 [0.0748, 0.0874] | 0.10 | 0.065 [0.061, 0.068] | 1346.6 [1297.9, 1394.8] |

### T6.1 Cs-137 counts against s_meas

| throughput/day | cadence | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |
|---|---|---|---|---|---|---|
| 1020 | 1/h | 19.00 | 0.0725 [0.0667, 0.0786] | 0.03 | 0.007 [0.006, 0.008] | 23.2 [21.6, 24.9] |
| 1020 | 1/h | 19.00 | 0.0725 [0.0667, 0.0786] | 0.05 | 0.014 [0.012, 0.015] | 24.3 [23.1, 25.4] |
| 1020 | 1/h | 19.00 | 0.0725 [0.0667, 0.0786] | 0.10 | 0.068 [0.064, 0.071] | 25.9 [25.5, 26.3] |
| 1020 | 1/shift | 45.50 | 0.0796 [0.0736, 0.0861] | 0.03 | 0.058 [0.055, 0.061] | 165.6 [161.1, 169.8] |
| 1020 | 1/shift | 45.50 | 0.0796 [0.0736, 0.0861] | 0.05 | 0.142 [0.137, 0.146] | 169.8 [167.1, 172.3] |
| 1020 | 1/shift | 45.50 | 0.0796 [0.0736, 0.0861] | 0.10 | 0.500 [0.493, 0.507] | 137.0 [135.8, 138.0] |
| 1020 | 1/day | 66.75 | 0.0796 [0.0736, 0.0861] | 0.03 | 0.142 [0.138, 0.147] | 415.6 [407.8, 423.6] |
| 1020 | 1/day | 66.75 | 0.0796 [0.0736, 0.0861] | 0.05 | 0.320 [0.314, 0.326] | 396.0 [391.5, 400.5] |
| 1020 | 1/day | 66.75 | 0.0796 [0.0736, 0.0861] | 0.10 | 0.733 [0.727, 0.739] | 244.1 [242.2, 246.0] |
| 3800 | 1/h | 39.25 | 0.0801 [0.0740, 0.0866] | 0.03 | 0.011 [0.010, 0.012] | 93.2 [87.9, 98.0] |
| 3800 | 1/h | 39.25 | 0.0801 [0.0740, 0.0866] | 0.05 | 0.032 [0.029, 0.034] | 93.7 [91.3, 96.1] |
| 3800 | 1/h | 39.25 | 0.0801 [0.0740, 0.0866] | 0.10 | 0.207 [0.202, 0.213] | 90.2 [89.3, 91.0] |
| 3800 | 1/shift | 116.75 | 0.0786 [0.0726, 0.0850] | 0.03 | 0.066 [0.063, 0.070] | 619.7 [605.0, 634.3] |
| 3800 | 1/shift | 116.75 | 0.0786 [0.0726, 0.0850] | 0.05 | 0.186 [0.180, 0.191] | 615.5 [607.9, 623.5] |
| 3800 | 1/shift | 116.75 | 0.0786 [0.0726, 0.0850] | 0.10 | 0.619 [0.612, 0.625] | 422.4 [419.6, 425.4] |
| 3800 | 1/day | 176.00 | 0.0813 [0.0751, 0.0877] | 0.03 | 0.152 [0.147, 0.157] | 1483.5 [1456.5, 1511.8] |
| 3800 | 1/day | 176.00 | 0.0813 [0.0751, 0.0877] | 0.05 | 0.368 [0.362, 0.375] | 1344.9 [1329.9, 1359.7] |
| 3800 | 1/day | 176.00 | 0.0813 [0.0751, 0.0877] | 0.10 | 0.810 [0.804, 0.815] | 708.0 [703.3, 713.0] |

## Verdict

Named cadence, T6.2 ratio: None; T6.1 Cs-137: None. Verdict changes: false. The burnup-bias results are unchanged (results_T6_2.json was not modified).
