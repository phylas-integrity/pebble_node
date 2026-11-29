# Study C: gaps

Qualification Q: spectrum_model: unreconciled (absolute counts 2.85-17.52x Nabielek Table 1). Task names are the existing open or listed tasks; none is claimed done here.

| claim | status | what would change it | task that would do it |
|---|---|---|---|
| C4 (equicorrelated refit restores coverage at every pass) | partial | Pass 1 coverage is 0.9304 against the 0.93 limit and is untouched by any update model because pass 1 has no earlier pass; its bootstrap CI (0.9182 to 0.9428) includes 0.93. Closing it needs either a larger pass-1 sample or a first-pass interval calibration (the shared conformal q is 1.5826), which changes T2.1 rather than the update. Passes 3 and 4 (0.8873, 0.8765) are within the band but close to its lower edge, so a different test draw could move them. | No existing task. A T2.1 pass-conditioned conformal recalibration would be a new task; it is not claimed here |
| C2 (sequential coverage in band at every pass) | contradicted | Pass 6 has 208 rows, so its coverage CI is wide (0.8152 to 0.9083 in T3.1); more pass-6 rows would tighten it. A pass-6 band result needs more simulated pebbles, not a different model. | Larger test set on the pass-6 population (needs new test sets; not an existing task) |
| C5 (sequential lowers false reloads) | contradicted | The false-reload difference (0.0091) has a CI that includes 0 and is based on 220 rows with true burnup at or above 160 GWd/tHM in the pooled set (142 of them at pass 6). Deciding it needs more high-burnup pebbles. | Larger high-burnup test set; no existing task |
| C6 (holds on measured multi-pass data) | not yet tested | Measured spectra of the same pebbles over several passes with an independent burnup label. | T8.1 detector purchase and TH.1a station benchmark (data path); the multi-pass measurement itself is not an existing task |
| C3 (rho above 0) | supported | One limit: rho is the within-pebble correlation of standardised T2.1 residuals on simulated data. It would change if the T2.1 model were retrained (T2.2b, if funded, would change the model, not this estimate). | none needed |

## Not claimed
- No claim that the prior adds information beyond T2.1. The JSON shows only that the width ratio is close to 1 (0.9889).
- No claim about absolute burnup values for a real fuel pebble.
