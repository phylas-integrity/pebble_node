# T6.1 monitoring report (toy scale)

Design: monitoring/t6_1/DESIGN.md. Simulated from a fitted per-pass count model (not per-pebble spectra); see the design.

CUSUM slack k = 0.0922 (half the mean z shift of a 5 percent step, 0.1844). Threshold h per cadence and throughput is the smallest grid value with in-control alarm rate <= 0.08 per day. Validation: 8000 in-control days; TPR: 20000 streams per offset.

| throughput/day | cadence | interval (pebbles) | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |
|---|---|---|---|---|---|---|---|
| 1020 | 1/h | 42 | 19.00 | 0.0725 [0.0667, 0.0786] | 0.03 | 0.007 [0.006, 0.008] | 23.2 [21.6, 24.9] |
| 1020 | 1/h | 42 | 19.00 | 0.0725 [0.0667, 0.0786] | 0.05 | 0.014 [0.012, 0.015] | 24.3 [23.1, 25.4] |
| 1020 | 1/h | 42 | 19.00 | 0.0725 [0.0667, 0.0786] | 0.10 | 0.068 [0.064, 0.071] | 25.9 [25.5, 26.3] |
| 1020 | 1/shift | 340 | 45.50 | 0.0796 [0.0736, 0.0861] | 0.03 | 0.058 [0.055, 0.061] | 165.6 [161.1, 169.8] |
| 1020 | 1/shift | 340 | 45.50 | 0.0796 [0.0736, 0.0861] | 0.05 | 0.142 [0.137, 0.146] | 169.8 [167.1, 172.3] |
| 1020 | 1/shift | 340 | 45.50 | 0.0796 [0.0736, 0.0861] | 0.10 | 0.500 [0.493, 0.507] | 137.0 [135.8, 138.0] |
| 1020 | 1/day | 1020 | 66.75 | 0.0796 [0.0736, 0.0861] | 0.03 | 0.142 [0.138, 0.147] | 415.6 [407.8, 423.6] |
| 1020 | 1/day | 1020 | 66.75 | 0.0796 [0.0736, 0.0861] | 0.05 | 0.320 [0.314, 0.326] | 396.0 [391.5, 400.5] |
| 1020 | 1/day | 1020 | 66.75 | 0.0796 [0.0736, 0.0861] | 0.10 | 0.733 [0.727, 0.739] | 244.1 [242.2, 246.0] |
| 3800 | 1/h | 158 | 39.25 | 0.0801 [0.0740, 0.0866] | 0.03 | 0.011 [0.010, 0.012] | 93.2 [87.9, 98.0] |
| 3800 | 1/h | 158 | 39.25 | 0.0801 [0.0740, 0.0866] | 0.05 | 0.032 [0.029, 0.034] | 93.7 [91.3, 96.1] |
| 3800 | 1/h | 158 | 39.25 | 0.0801 [0.0740, 0.0866] | 0.10 | 0.207 [0.202, 0.213] | 90.2 [89.3, 91.0] |
| 3800 | 1/shift | 1267 | 116.75 | 0.0786 [0.0726, 0.0850] | 0.03 | 0.066 [0.063, 0.070] | 619.7 [605.0, 634.3] |
| 3800 | 1/shift | 1267 | 116.75 | 0.0786 [0.0726, 0.0850] | 0.05 | 0.186 [0.180, 0.191] | 615.5 [607.9, 623.5] |
| 3800 | 1/shift | 1267 | 116.75 | 0.0786 [0.0726, 0.0850] | 0.10 | 0.619 [0.612, 0.625] | 422.4 [419.6, 425.4] |
| 3800 | 1/day | 3800 | 176.00 | 0.0813 [0.0751, 0.0877] | 0.03 | 0.152 [0.147, 0.157] | 1483.5 [1456.5, 1511.8] |
| 3800 | 1/day | 3800 | 176.00 | 0.0813 [0.0751, 0.0877] | 0.05 | 0.368 [0.362, 0.375] | 1344.9 [1329.9, 1359.7] |
| 3800 | 1/day | 3800 | 176.00 | 0.0813 [0.0751, 0.0877] | 0.10 | 0.810 [0.804, 0.815] | 708.0 [703.3, 713.0] |

## Verdict

Not achievable: no cadence among 1/h, 1/shift, 1/day reaches TPR >= 0.95 at a 5 percent offset with FPR upper bound <= 0.1 per day at both throughputs under this statistic (criteria per cadence in the JSON, key meets_criterion).

Reading of the result: the per-pebble z shift of a step is a fraction of one standard deviation because burnup spread dominates the reference sd, and a persistent 0.02 reading error on s_meas is itself a step of comparable size, so h must be large to hold the false-alarm rate and detection is slow relative to the interval. Long intervals help TPR; short intervals reset the CUSUM before it can accumulate.
