# Study D: gaps

Scale: toy. Task names are the existing open or listed tasks; none is claimed done here.

**TD.4 (real records) is the paper's core and has not started. It needs the CESMD record list from the user. TD.2, TD.3 and TD.5 have no brief, and their content is not stated in the repo; no claim or gap below is attached to them beyond this note.**

## Partial or not yet tested

| claim | what is missing | what would change it | task that would do it |
|---|---|---|---|
| D7 (under-contracted variance head at the stopping point) | The evidence is a replay of the training recipe with diagnostic test numbers at each epoch. No retraining with a different stopping rule judged on held-out data was run, and there is one seed. | Retrain with a stopping rule or a variance-head schedule chosen on val, then report test coverage once; several seeds. | none open (a follow-up of TD.1; not assigned) |
| D8 (one temperature recalibrates the seismic model) | Two 250-record halves give 0.892 and 0.936; one bootstrap interval spans nominal; there is no third split. | Cross-validated temperature over all 500 records with repeated splits; this is also what T4.1 already does with the conformal factor, so a direct comparison of the two recalibrations is missing. | none open (a follow-up of TD.1 and T4.1; not assigned) |
| D10 (conformal factor protects the quantised model) | No JSON applies a conformal factor to any quantised model. T4.1 fits on float outputs; TD.6 and T5.2 report nominal Gaussian intervals only, without conformal rescaling. | Fit the factor on the float model, apply it to the quantised outputs, and compare coverage with the unscaled quantised intervals on both instruments; also test refitting the factor on the quantised model. | none open (joins Study A and Study D; a new task would be needed) |
| D11 (real records) | Every number in Study D is simulated. | The same T4.1 and TD.1 procedures on real strong-motion building records. | TD.4 (not started; needs the CESMD record list from the user) |
| D12 (TD.2, TD.3, TD.5) | No brief. | A brief for each; until then nothing is claimed. | TD.2, TD.3, TD.5 (no brief) |

## Narrower limits on supported claims

| claim | limit | what would change it | task |
|---|---|---|---|
| D2 | The seismic pool is 500 records; one split has 250 evaluation records, so one split scatters by about 2 pp and the split range at the 90 percent level is 84.0 to 94.8 percent. | More simulated records, or real ones. | TD.4 for real records |
| D4 | The OOD values are context only; the acceptance rule is in-distribution. The pebble and seismic OOD sets are fixed shifts (pebble mu 0.6; seismic test_ood), not a family of shifts. | A shift family with a conformal method designed for shift, outside the current scope. | none open |
| D5, D6 | One trained seismic model (one seed); the noise-free path is outside the training distribution, so the noise draws define the floor and are not a bias estimate. | Several seeds; a model trained with noise-free inputs in the mix. | none open |
| D9 | One model per domain; detail and the coverage-loss bound are in studies/A (A13, A16). | See studies/A/gaps.md. | T5.3, T5.4 boards for hardware fidelity |
| D1, D3 | Rest on the toy spectrum model (Q); the pebble conformal factor and coverage are properties of that simulation. | A reconciled spectrum model or measured spectra (studies/B gaps: R3.2 follow-up with a cited irradiation history; T8.1 and TH.1a for the data path). | R3.2 follow-up; T8.1; TH.1a |

## What is not claimed
- No claim about real buildings or real records.
- No claim that the conformal quantile transfers across the two instruments or under shift.
- No claim about any content of TD.2, TD.3 or TD.5.
