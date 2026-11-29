# T6.2 monitoring report (toy scale, spectrum model unreconciled)

Design: monitoring/t6_2/DESIGN.md (written before the run). Statistic: CUSUM on the pass-conditioned Cs-134/Cs-137 peak-count ratio. Sensitivity and live fraction multiply both peaks and cancel in the ratio.

CUSUM slack k = 0.0747 (half the mean z shift, 0.1493, of a 5 percent ratio bias). z clipped to +-4.0. Threshold h per cadence and throughput: smallest grid value with in-control alarm rate <= 0.08 per day (calibration streams only). Validation: 8000 in-control days; TPR: 20000 streams per offset.

Fitted exponents of the toy rates against burnup: Cs-134 2.309, Cs-137 0.991, so d ln R / d ln B = 1.318 and a 5 percent ratio bias equals a burnup-scale shift of 3.8 percent. Cs-134 and Cs-137 count-noise correlation rho = -0.014.

Fraction of the pass-conditional reference variance that is counting noise (delta method, passes 1 to 6): 0.005, 0.039, 0.086, 0.128, 0.134, 0.289. The rest is burnup spread within a pass (and, in pass 1, the heavy low-count tail the delta method does not capture).

## Fault A: sensitivity step (the T6.1 fault; acceptance is evaluated here)

### TPR for a true-sensitivity step, with the zero-offset baseline (offset 0.00 rows = chance alarm probability inside one interval)

| throughput/day | cadence | interval (pebbles) | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |
|---|---|---|---|---|---|---|---|
| 1020 | 1/h | 42 | 16.25 | 0.0759 [0.0700, 0.0822] | 0.00 | 0.002 [0.002, 0.003] | 17.6 [14.7, 20.4] |
| 1020 | 1/h | 42 | 16.25 | 0.0759 [0.0700, 0.0822] | 0.03 | 0.003 [0.002, 0.003] | 16.5 [13.3, 19.7] |
| 1020 | 1/h | 42 | 16.25 | 0.0759 [0.0700, 0.0822] | 0.05 | 0.003 [0.002, 0.004] | 18.7 [15.5, 21.6] |
| 1020 | 1/h | 42 | 16.25 | 0.0759 [0.0700, 0.0822] | 0.10 | 0.003 [0.002, 0.004] | 18.0 [15.5, 20.7] |
| 1020 | 1/shift | 340 | 29.00 | 0.0775 [0.0715, 0.0838] | 0.00 | 0.019 [0.017, 0.021] | 137.3 [129.4, 145.4] |
| 1020 | 1/shift | 340 | 29.00 | 0.0775 [0.0715, 0.0838] | 0.03 | 0.019 [0.018, 0.021] | 136.5 [127.8, 145.1] |
| 1020 | 1/shift | 340 | 29.00 | 0.0775 [0.0715, 0.0838] | 0.05 | 0.021 [0.019, 0.023] | 137.0 [128.8, 145.0] |
| 1020 | 1/shift | 340 | 29.00 | 0.0775 [0.0715, 0.0838] | 0.10 | 0.021 [0.019, 0.023] | 147.3 [138.7, 155.4] |
| 1020 | 1/day | 1020 | 33.00 | 0.0780 [0.0720, 0.0844] | 0.00 | 0.049 [0.047, 0.053] | 360.5 [345.8, 375.4] |
| 1020 | 1/day | 1020 | 33.00 | 0.0780 [0.0720, 0.0844] | 0.03 | 0.052 [0.049, 0.055] | 369.2 [354.8, 384.2] |
| 1020 | 1/day | 1020 | 33.00 | 0.0780 [0.0720, 0.0844] | 0.05 | 0.054 [0.051, 0.057] | 363.8 [349.2, 378.4] |
| 1020 | 1/day | 1020 | 33.00 | 0.0780 [0.0720, 0.0844] | 0.10 | 0.059 [0.056, 0.062] | 365.6 [351.6, 379.1] |
| 3800 | 1/h | 158 | 28.50 | 0.0816 [0.0755, 0.0881] | 0.00 | 0.002 [0.002, 0.003] | 71.6 [60.4, 83.2] |
| 3800 | 1/h | 158 | 28.50 | 0.0816 [0.0755, 0.0881] | 0.03 | 0.003 [0.002, 0.004] | 64.4 [54.4, 74.8] |
| 3800 | 1/h | 158 | 28.50 | 0.0816 [0.0755, 0.0881] | 0.05 | 0.003 [0.002, 0.004] | 65.1 [54.1, 76.9] |
| 3800 | 1/h | 158 | 28.50 | 0.0816 [0.0755, 0.0881] | 0.10 | 0.003 [0.003, 0.004] | 69.5 [59.2, 80.4] |
| 3800 | 1/shift | 1267 | 41.50 | 0.0829 [0.0767, 0.0894] | 0.00 | 0.019 [0.017, 0.021] | 454.8 [424.5, 485.1] |
| 3800 | 1/shift | 1267 | 41.50 | 0.0829 [0.0767, 0.0894] | 0.03 | 0.017 [0.015, 0.019] | 457.5 [422.8, 491.2] |
| 3800 | 1/shift | 1267 | 41.50 | 0.0829 [0.0767, 0.0894] | 0.05 | 0.021 [0.019, 0.023] | 456.0 [426.8, 484.9] |
| 3800 | 1/shift | 1267 | 41.50 | 0.0829 [0.0767, 0.0894] | 0.10 | 0.023 [0.021, 0.026] | 466.3 [440.5, 492.5] |
| 3800 | 1/day | 3800 | 43.75 | 0.0809 [0.0748, 0.0874] | 0.00 | 0.043 [0.040, 0.046] | 1242.6 [1184.9, 1303.3] |
| 3800 | 1/day | 3800 | 43.75 | 0.0809 [0.0748, 0.0874] | 0.03 | 0.050 [0.047, 0.053] | 1261.4 [1208.6, 1315.4] |
| 3800 | 1/day | 3800 | 43.75 | 0.0809 [0.0748, 0.0874] | 0.05 | 0.054 [0.051, 0.057] | 1254.0 [1206.5, 1302.3] |
| 3800 | 1/day | 3800 | 43.75 | 0.0809 [0.0748, 0.0874] | 0.10 | 0.065 [0.061, 0.068] | 1346.6 [1297.9, 1394.8] |

## Fault B: burnup-scale bias (Cs-134/Cs-137 ratio scaled by 1 + offset)

### TPR for a ratio bias

| throughput/day | cadence | interval (pebbles) | h | FPR/day [95% CI] | offset | TPR [95% Wilson CI] | delay mean pebbles [95% bootstrap CI] |
|---|---|---|---|---|---|---|---|
| 1020 | 1/h | 42 | 16.25 | 0.0759 [0.0700, 0.0822] | 0.03 | 0.005 [0.005, 0.007] | 19.2 [17.3, 21.2] |
| 1020 | 1/h | 42 | 16.25 | 0.0759 [0.0700, 0.0822] | 0.05 | 0.012 [0.010, 0.013] | 23.9 [22.6, 25.2] |
| 1020 | 1/h | 42 | 16.25 | 0.0759 [0.0700, 0.0822] | 0.10 | 0.052 [0.049, 0.055] | 26.2 [25.6, 26.7] |
| 1020 | 1/shift | 340 | 29.00 | 0.0775 [0.0715, 0.0838] | 0.03 | 0.050 [0.047, 0.053] | 169.6 [165.3, 174.2] |
| 1020 | 1/shift | 340 | 29.00 | 0.0775 [0.0715, 0.0838] | 0.05 | 0.169 [0.164, 0.174] | 172.2 [170.0, 174.4] |
| 1020 | 1/shift | 340 | 29.00 | 0.0775 [0.0715, 0.0838] | 0.10 | 0.602 [0.595, 0.609] | 119.4 [118.5, 120.3] |
| 1020 | 1/day | 1020 | 33.00 | 0.0780 [0.0720, 0.0844] | 0.03 | 0.166 [0.161, 0.172] | 422.4 [415.2, 429.7] |
| 1020 | 1/day | 1020 | 33.00 | 0.0780 [0.0720, 0.0844] | 0.05 | 0.508 [0.501, 0.515] | 357.2 [353.7, 360.7] |
| 1020 | 1/day | 1020 | 33.00 | 0.0780 [0.0720, 0.0844] | 0.10 | 0.847 [0.842, 0.852] | 152.9 [151.9, 153.9] |
| 3800 | 1/h | 158 | 28.50 | 0.0816 [0.0755, 0.0881] | 0.03 | 0.006 [0.005, 0.007] | 91.9 [85.7, 97.7] |
| 3800 | 1/h | 158 | 28.50 | 0.0816 [0.0755, 0.0881] | 0.05 | 0.029 [0.027, 0.031] | 99.4 [97.0, 101.7] |
| 3800 | 1/h | 158 | 28.50 | 0.0816 [0.0755, 0.0881] | 0.10 | 0.230 [0.225, 0.236] | 89.5 [88.7, 90.3] |
| 3800 | 1/shift | 1267 | 41.50 | 0.0829 [0.0767, 0.0894] | 0.03 | 0.104 [0.100, 0.108] | 579.2 [568.1, 590.7] |
| 3800 | 1/shift | 1267 | 41.50 | 0.0829 [0.0767, 0.0894] | 0.05 | 0.469 [0.462, 0.476] | 485.8 [481.5, 490.3] |
| 3800 | 1/shift | 1267 | 41.50 | 0.0829 [0.0767, 0.0894] | 0.10 | 0.838 [0.833, 0.843] | 198.4 [197.3, 199.6] |
| 3800 | 1/day | 3800 | 43.75 | 0.0809 [0.0748, 0.0874] | 0.03 | 0.330 [0.324, 0.337] | 1357.6 [1339.1, 1376.4] |
| 3800 | 1/day | 3800 | 43.75 | 0.0809 [0.0748, 0.0874] | 0.05 | 0.798 [0.792, 0.803] | 702.1 [695.7, 708.3] |
| 3800 | 1/day | 3800 | 43.75 | 0.0809 [0.0748, 0.0874] | 0.10 | 0.945 [0.942, 0.948] | 213.2 [212.1, 214.4] |

## Verdict

Not achievable: no cadence among 1/h, 1/shift, 1/day reaches TPR >= 0.95 at a 5 percent sensitivity offset with FPR upper bound <= 0.1 per day at both throughputs with the ratio statistic (criteria per cadence in the JSON, key meets_criterion).

At 1020 pebbles/day: ratio statistic, sensitivity step of 5 percent, best cadence 1/day: TPR 0.054 [0.051, 0.057], against a zero-offset chance level of 0.049. Ratio bias of 5 percent, best cadence 1/day: TPR 0.508 [0.501, 0.515]. T6.1 (Cs-137 counts, sensitivity step of 5 percent), best cadence 1/day: TPR 0.320 [0.314, 0.326].

At 3800 pebbles/day: ratio statistic, sensitivity step of 5 percent, best cadence 1/day: TPR 0.054 [0.051, 0.057], against a zero-offset chance level of 0.043. Ratio bias of 5 percent, best cadence 1/day: TPR 0.798 [0.792, 0.803]. T6.1 (Cs-137 counts, sensitivity step of 5 percent), best cadence 1/day: TPR 0.368 [0.362, 0.375].

Burnup-scale bias (extra, not the acceptance fault): no cadence meets the same criterion either.

Reading: the ratio statistic is blind to the sensitivity step by construction, because both peaks scale together; its detection probability for that fault stays near (at most a few hundredths above, from the additive bias terms of the count model) the chance alarm level in the baseline rows. It only sees a change in the ratio itself (fault B), and even there the burnup spread inside a pass dominates the reference sd, so a 5 percent bias is a small z shift per pebble. The two faults need different statistics: Cs-137 counts against the check-source sensitivity (T6.1) for drift, the ratio for a burnup-scale or Cs-134 efficiency error.
