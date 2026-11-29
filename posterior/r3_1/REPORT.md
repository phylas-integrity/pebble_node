# R3.1 report: hybrid CNN

Scale: toy. Spectrum model: unreconciled. Design: DESIGN.md (written before any result). All numbers come from results_R3_1.json.

Inputs added at FC: the four T2.1 scalars (asinh Cs-137 rate, asinh Cs-134 rate, 1/sqrt n137, 1/sqrt n134), plus pass/10 as a recorded deviation (see DESIGN.md). Parameters: 37154.

| s | n rows | coverage | 95% CI | in band | NLL | T2.1 NLL | RMSE |
|---|---|---|---|---|---|---|---|
| 0.70 | 2071 | 0.8600 | [0.8454, 0.8747] | False | 2.2619 | 2.0711 | 2.4484 |
| 0.85 | 2071 | 0.9063 | [0.8944, 0.9186] | True | 2.0745 | 1.9778 | 2.0795 |
| 1.00 | 2071 | 0.9102 | [0.8977, 0.9225] | True | 2.0465 | 1.9440 | 2.0130 |
| 1.15 | 2071 | 0.9092 | [0.8970, 0.9213] | True | 2.0290 | 1.8878 | 1.9717 |
| 1.30 | 2071 | 0.9020 | [0.8896, 0.9147] | True | 2.0094 | 1.9047 | 1.9481 |

Mean NLL over the five sets: 2.0843. Reference (T2.1 mean, same averaging): 1.9571. Delta: 0.1272. Tolerance: 0.05. T2.2 attempt 3 mean NLL: 2.9333.

Verdict: failed: training defect suspected

T2.2b is to be opened.

Training: best epoch 29 of 30, train time 554 s.
