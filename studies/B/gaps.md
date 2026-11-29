# Study B: gaps

Qualification Q: spectrum_model: unreconciled (absolute counts 2.85-17.52x Nabielek Table 1). Task names are the existing open or listed tasks; none is claimed done here.

## Partial or not yet tested

| claim | what is missing | what would change it | task that would do it |
|---|---|---|---|
| B3 (relative uncertainty in band, absolute counts open) | The band check passes but the simulated Table 1 counts are 2.85-17.52x the paper. R3.2 attributes the dominant term to the short-lived to Cs-137 activity ratio at discharge (Nb-97 2.45, Ce-143 2.37, I-132 6.18 relative to Cs-137); the irradiation-history parameters that would fix it (D1 last-pass irradiation, D2 200 MWth) were not cited, so they were not applied. | A cited irradiation history for the Nabielek pebble that brings every Table 1 ratio into 0.7-1.4 (or a cited setup difference), after which the R3.2 cascade (regenerate spectra, rerun T1.3, T1.3b, T2.1, T4.2, T6.1, T6.2) would be allowed to run and B3 could be restated on absolute counts. | R3.2 follow-up with a cited irradiation history |
| B3 / B5 (INET case) | T1.3b: INET relative uncertainty 4.21 percent against the 3 percent threshold, open and non-blocking; only rerun under the R3.2 cascade. | Either the INET value falls below 3 percent after the cascade, or the 3 percent threshold is shown to apply to a different counting geometry. | T1.3b |
| B12 (transfer to measured spectra) | Every Study B result is on simulated spectra. No measured spectrum from a real detector enters any JSON. | Measured spectra with a known sensitivity change, run through the same T2.1 / T4.2 / T6.1 / T6.2 protocols. | T8.1 (detector purchase) and TH.1a (station benchmark) for the data path; TD.4 is listed as "not started" and its content is not stated in the repo, so no claim is attached to it |

## Contradicted claims: what would reopen them

| claim | what would change the verdict | task |
|---|---|---|
| B4 (Table 1 absolute counts) | Same as B3: a cited irradiation history for the Nabielek pebble. A common normalisation was tried (A1a, A1b, A1c) and rejected because the Cs-137 relative uncertainty left its band (18.44, 12.24, 13.05 percent against 4.33-9.75), and the line-to-line ratios differ, so no single scale fits. | R3.2 follow-up with a cited irradiation history |
| B8, B13 (CNN beats or matches template MLP) | T2.2b (opened by R3.1): the hybrid that sees every T2.1 input still loses on NLL, which points to a training defect rather than to missing information; T2.2b diagnoses it. |
| B8 (earlier note) | A different architecture or training budget, run on the same shared test sets. The verdict covers three attempts at toy scale only; it does not show that a learned spectral model cannot win. Not opened by user decision. | T2.2b, if funded |
| B9 (Cs-137 CUSUM meets TPR 0.95 at a 5 percent step) | A different statistic, a longer window, or a higher counting rate. T6.1 shows the best TPR at 5 percent is 0.3683 and the 0.95 target is not reached at any cadence or throughput tested. | none open; a new task would be needed |
| B10 (ratio detects sensitivity step) | The JSON shows only that TPR at 5 percent is near the no-offset rate (0.0536 against 0.0495 at 1020/day). Why the ratio is blind to the step is not tested here. | none open |
| B11 (ratio meets TPR 0.95 for a burnup-scale bias) | Higher throughput and daily cadence raise TPR to 0.798 at 3800/day but not to 0.95. | none open |

## What is not claimed
- No claim says T2.2 is negative in general (three attempts, toy scale, one architecture).
- No claim says the detection limits (B9-B11) are properties of a real station.
- No statement of absolute count rates in a real HPGe detector.
