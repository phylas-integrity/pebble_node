# R3.3 report: T3.1 coverage after an equicorrelated sequential update

Verdict: **T3.1 failed**. Scale: toy. Numbers: posterior/r3_3/results_R3_3.json, posterior/r3_3/diagnosis.json.

## Diagnosis (written before the refit)
rho (between-pass correlation of standardized residuals within a pebble): cal 0.1940, 95% CI [0.1666, 0.2213] (1050 pebbles); test 0.1921, 95% CI [0.1671, 0.2175] (1579 pebbles). Cluster bootstrap over pebbles, 2000 resamples, seed 20261103.
The T3.1 run had no cal predictions, so cal spectra were generated with the T3.1 pipeline (seed 31001, cal-split pebbles, T2.1 v2 model unchanged).
Condition (cal CI excludes 0): met, refit run.

## Refit
Model: filtering posterior of B_k given l_j (j<=k) with observation errors equicorrelated (rho) with variance varL_j, prior random walk of T3.1; exact Gaussian conditioning; q unchanged. rho used: 0.1940 (cal only). q unchanged (1.5826). One evaluation on test, 1579 pebbles resampled 2000 times.

| group | n | cov indep | cov original seq | cov refit | in band (refit) | width ratio original | width ratio refit |
|---|---|---|---|---|---|---|---|
| pooled | 7710 | 0.9043 | 0.9013 | 0.9031 [0.8960, 0.9104] | True | 0.9889 [0.9885, 0.9893] | 0.9928 [0.9925, 0.9931] |
| pass_1 | 1552 | 0.9304 | 0.9304 | 0.9304 [0.9182, 0.9428] | False | 1.0008 [1.0008, 1.0008] | 1.0008 [1.0008, 1.0008] |
| pass_2 | 1579 | 0.9132 | 0.9082 | 0.9145 [0.9012, 0.9278] | True | 0.9924 [0.9923, 0.9925] | 0.9976 [0.9976, 0.9977] |
| pass_3 | 1579 | 0.8911 | 0.8904 | 0.8873 [0.8714, 0.9025] | True | 0.9916 [0.9916, 0.9917] | 0.9952 [0.9952, 0.9953] |
| pass_4 | 1579 | 0.8790 | 0.8740 | 0.8765 [0.8594, 0.8917] | True | 0.9892 [0.9889, 0.9894] | 0.9924 [0.9923, 0.9926] |
| pass_5 | 1213 | 0.9151 | 0.9110 | 0.9118 [0.8946, 0.9278] | True | 0.9776 [0.9768, 0.9784] | 0.9832 [0.9826, 0.9838] |
| pass_6 | 208 | 0.8702 | 0.8654 | 0.8846 [0.8384, 0.9256] | True | 0.9474 [0.9451, 0.9496] | 0.9622 [0.9604, 0.9639] |

Pooled width (mean 2 q sd): independent 5.7310 [5.7006, 5.7608], original sequential 5.6672 [5.6392, 5.6949], refit 5.6895 [5.6609, 5.7179].
Band: [0.87, 0.93]. Groups out of band after the refit: pass_1.

## Reading
The residual correlation is real (CI far from 0 on both splits), but the per-pass coverage failures are not mainly a correlation effect. Pass 1 is unchanged by any sequential update (it has no earlier pass), and its coverage is 0.9304 [0.9182, 0.9428], above the band edge 0.93; it fails by construction. The refit moves passes 2-6 only a little, and pass 6 comes into band (0.8846 [0.8384, 0.9256]) while the pooled width reduction shrinks (ratio 0.9928 versus 0.9889 originally). The rho-implied coverage in diagnosis.json (a naive bound that treats all passes as equally informative) is far below the observed coverage, because the T2.1 sd values are conservative (sd of z at pass 1 is 0.8759 on test). No tuning on test was done; pass 1 would need a different q or a recalibrated T2.1 sd, which is outside R3.3.

T3.1 stays failed (failing groups before: pass_1, pass_6; after: pass_1).
