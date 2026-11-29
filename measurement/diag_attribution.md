# T1.3 diagnosis B2: attribution of the Nabielek-case uncertainty

Source of every number: measurement/diag_nabielek.json (script measurement/diag_nabielek.py). Case: HPGe, 9.2 FIMA percent, 55 h, 10 s, 4096 bins, paper least-squares estimator.

## B1 summary

- Incident rate 19730 cps, live fraction 0.760, recorded rate 14996 cps (tau 16 us).
- Net Cs-137 photopeak 293.8 counts; expected fitted estimate 257.0 counts (ratio 0.875).
- Analytic relative uncertainty of the net peak 7.74 percent (Nabielek 6.5 percent, ratio 1.19). Implied burnup uncertainty 8.45 percent with the full-chain slope 0.916 (ratio 1.30).
- 200 Poisson replicates: net-peak relative SD 7.63 percent (analytic 7.74; sampling precision of an SD from 200 draws is 5.0 percent), inferred burnup relative SD 8.32 percent.

## Ablation (each term switched off one at a time; exact analytic variance of the linear estimator)

| term switched off | relative uncertainty (percent) | change (percentage points) |
|---|---|---|
| none (baseline) | 7.74 | 0.00 |
| dead time (ideal detector, live fraction 1, same real time) | 6.75 | -0.99 |
| ambient background | 7.74 | 0.00 |
| Compton continuum of the pebble lines | 7.50 | -0.24 |
| all continuum and ambient background | 7.50 | -0.24 |
| interferers removed from the data, fit unchanged | 7.65 | -0.09 |
| interferers removed from data and fit | 7.35 | -0.38 |
| all other photopeaks removed (Cs-137 photopeak + continuum + bg only) | 6.64 | -1.10 |
| only the Cs-137 photopeak (Poisson floor sqrt(N)/N) | 6.43 | -1.31 |
| sensitivity nuisance fixed at 1 | 7.74 | 0.00 |
| exact inventory (no interpolation error) | 7.74 | 0.00 |

## Attribution

The dominant term is the counting statistics of the Cs-137 peak itself. With only the Cs-137 photopeak present the uncertainty is still 6.43 percent, so removing everything else lowers the figure by only the amount in the last table column. The photopeak has 293.8 counts, whose pure Poisson floor is below the fit result because the five-column fit also pays for the neighbouring lines it must separate.
Second: dead time (-0.99 percentage points), the cost of the live fraction 0.760. Third: the interferers in the fit (-0.38 points removed from data and fit). The Compton continuum of the pebble lines is negligible here (-0.24 points) and so is the ambient background. Sensitivity (fixed at 1.0 in the acceptance case) and the inventory interpolation (-0.0045 percent bound, deterministic) add no variance.
Note on the toy dataset: it draws a lognormal sensitivity with sigma 0.08, which adds 8 percent in quadrature and gives 11.13 percent; that is not part of the Nabielek statistical comparison.

## Direction of the difference

The simulated uncertainty is too LARGE versus Nabielek by a factor 1.19 (net peak) and 1.30 (burnup), both inside the two-sided band 4.33 to 9.75 percent. It is not a failure of the acceptance band.

## Caveat: the pass is partly a cancellation

Table-1 ratios (model over paper): nb97 7.00, cs137 2.85, ce143 6.73, i132 17.52, background 3.01. The generator has 2.85 times the paper Cs-137 counts, which lowers the relative error, and far more I-132 and Nb-97, which raise it. The paper scaling 0.66 over sqrt(N) gives 3.85 percent for the model count and 6.50 percent for 103 counts; at 103 counts a pure Poisson peak would be above the paper figure, so the paper relative error is not a plain counting error of Table-1 N. It is recorded, not tuned.

## B3 gates

F1 triggers only if the incident rate is above 50 kcps or the live fraction below 0.7: incident 19730 cps, live 0.760, so F1 and F2 are not triggered (cross-checks for the record: omega over the S6 factor 0.1325; model incident rate at the S5 conditions 14817 cps against the cited 30000 cps, with no steel attenuator modelled). F3 and F4 are not implicated (continuum change -0.24 points, interferers -0.09 points). F5: the comparison is like with like (Nabielek one-sigma statistical uncertainty of the Cs-137 amplitude against the simulated one-sigma fit uncertainty; the burnup figure adds the slope). No generator change was made.
