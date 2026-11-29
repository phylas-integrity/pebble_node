# R3.3 completion F6: coverage CIs and width ratio after the correlated-likelihood refit

Scale: toy. Spectrum model: unreconciled. Numbers: posterior/r3_3/completion_F6.json (computed by posterior/r3_3/completion_F6.py).

Source: saved T3.1 test predictions (posterior/t3_1/t3_1_preds.npz) with the R3.3 refit (common.filt_equi, cal-only rho 0.1940, q 1.5826) recomputed deterministically. No retraining, no new test evaluation; point estimates equal results_R3_3.json.
Bootstrap: pebble-cluster, 2000 resamples, seed 20261104, percentile 95%. Clopper-Pearson is exact 95% and treats pebble-passes as independent, so it is a secondary, optimistic-width interval.

| group | n | covered | refit coverage (bootstrap CI) | Clopper-Pearson CI | width ratio refit/indep (bootstrap CI) |
|---|---|---|---|---|---|
| pooled | 7710 | 6963 | 0.9031 [0.8960, 0.9098] | [0.8963, 0.9096] | 0.9928 [0.9925, 0.9931] |
| pass_1 | 1552 | 1444 | 0.9304 [0.9176, 0.9428] | [0.9166, 0.9426] | 1.0008 [1.0008, 1.0008] |
| pass_2 | 1579 | 1444 | 0.9145 [0.9006, 0.9278] | [0.8996, 0.9278] | 0.9976 [0.9976, 0.9977] |
| pass_3 | 1579 | 1401 | 0.8873 [0.8721, 0.9012] | [0.8706, 0.9025] | 0.9952 [0.9952, 0.9953] |
| pass_4 | 1579 | 1384 | 0.8765 [0.8594, 0.8923] | [0.8593, 0.8923] | 0.9924 [0.9922, 0.9926] |
| pass_5 | 1213 | 1106 | 0.9118 [0.8957, 0.9268] | [0.8944, 0.9271] | 0.9832 [0.9826, 0.9838] |
| pass_6 | 208 | 184 | 0.8846 [0.8413, 0.9245] | [0.8332, 0.9247] | 0.9622 [0.9605, 0.9638] |

Pass 1: coverage 0.9304, bootstrap CI [0.9176, 0.9428]. The CI straddles the band edge 0.93 and the pass-1 value is unchanged by the refit (no earlier pass).
Verdict is unchanged by the pre-set rule (point coverage must lie in [0.87, 0.93] at every pass): T3.1 stays failed. These numbers are recorded only; no rule was altered.
