# Study A: gaps

Scale: toy. Task names are the existing open or listed tasks; none is claimed done here. T5.3 and T5.4 (boards) are named in the close-out request; no brief or output for them exists in the repo.

## Partial or not yet tested

| claim | what is missing | what would change it | task that would do it |
|---|---|---|---|
| A4 (mu-ratio bracket for PTQ) | Six PTQ cells, one training seed per model, one calibration subsample; the bracket 5.895 to 10.961 is wide and does not cover QAT. | More points between the two ends of the bracket (a finer perturbation sweep, for example weight-only 4-bit or per-channel static output, named as a follow-up in hardware/t5_1/report.md), several seeds. | none open; a new task would be needed |
| A8 (resources and latency) | No synthesis: Vivado and Vitis are not installed. The analytic count and the rule4ml estimate disagree by more than an order of magnitude in DSP, and a board-sized design needs reuse factor above 1. | A synthesis run of the 16-, 12- and 10-bit types at a board-feasible reuse factor, with resource and latency reports. | T5.3 (board synthesis) |
| A12 (field upset rate) | TH.3 injects 1 to 128 chosen flips; it has no flip rate. A rate needs a dose or particle flux at the station and a bit cross-section for the target device. TH.1a stopped at its ornl_benchmark gate, so no station dose exists. | A station dose rate (TH.1a, after its benchmark gate is resolved) and a device cross-section, then expected flips per mission, to be compared with the 8-flip median crossing in TH.3. | TH.1a station dose; device cross-section not assigned to any task |
| A16 (coverage-loss bound) | The bound is exceeded at 12 of 54 points; T5.1 and T5.2 store only aggregate RMS perturbations, so the evaluation uses mean sigma and RMS mu, not per-row ratios. The independence and Gaussian-residual assumptions do not hold for the heavy-tailed seismic residual (TD.1 reports excess kurtosis) or for float models that are not calibrated. | Saving per-row mu_q, mu_f, sigma_f, sigma_q for every type (the predictions exist as npz files but are not in a JSON), then evaluating the bound per row and testing a corrected form (for example with the float residual-to-sigma ratio as a third parameter). | follow-up of T5.1, T5.2, TD.6 (not assigned) |
| A17 (bound at or below 3 pp implies no failure) | Post-hoc on 54 points of three related sweeps. It could fail with the next model. | A pre-registered threshold on r from A16, tested on a model not used here. | T5.3 or T5.4 boards, if a new model is run there |
| A19 (board fidelity of C simulation) | Every fixed-point number is from the generated C++ compiled with zig c++, not a board; clocking, DSP inference and bus effects are not exercised. | Run the same held-out set through a board build and compare predictions bit for bit with the C simulation. | T5.3, T5.4 boards |
| A20 (beyond toy and one network per domain) | One trained network per domain, simulated data only; TD.6 test_in has 250 records. | Real records through the same sweep. | TD.4 (real records; needs the CESMD record list from the user; not started) |

## Contradicted claims: what would reopen them

| claim | what would change the verdict | task |
|---|---|---|
| A16 (bound holds at every point) | Re-derivation with a per-row evaluation and a residual-scale term would be a new claim; it does not reopen this one. The sampled exceedances are small at low r (for example T5.1 v2 dynamic, drop 2.41 pp against 2.21 pp) and 3.68 pp at worst. | follow-up above |
| A18 (single r threshold) | A threshold exists only within a subset (A4, PTQ cells). A new ratio that includes sigma growth would be a different claim. | none open |

## What is not claimed
- No claim says quantisation damage is a property of a deployed board.
- No claim gives a flip rate or a time to failure.
- No claim says the coverage-loss expression is a theorem for the measured models; it is a conjecture that 12 of 54 points exceed.
- No claim covers real seismic records or real detector spectra.
