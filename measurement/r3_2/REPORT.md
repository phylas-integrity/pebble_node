# R3.2 Nabielek Table 1 reconciliation

Verdict: **failed: short-lived to Cs-137 activity ratio at discharge (irradiation history); I-132/Te-132 chain largest**. Band for sim/paper: [0.7, 1.4] or a cited setup difference. 1 of 5 entries in band after the applied fix; worst ratio 17.52 (I132 667.7 keV). Spectrum model: unreconciled.

| line | paper counts | sim before | ratio before | sim after | ratio after | in band |
|---|---|---|---|---|---|---|
| Nb97 657.9 keV | 77 | 539.0 | 7.00 | 539.0 | 7.00 | False |
| Ba137m 661.6 keV | 103 | 293.7 | 2.85 | 293.7 | 2.85 | False |
| Ce143 664.6 keV | 12 | 80.7 | 6.73 | 80.7 | 6.73 | False |
| I132 667.7 keV | 150 | 2628.0 | 17.52 | 2628.0 | 17.52 | False |
| background 646-676 keV | 155 | 467.2 | 3.01 | 157.5 | 1.02 | True |

## Attribution (ATTRIBUTION.md, written before any fix)
Dominant term: short-lived to Cs-137 activity ratio at discharge. Model over paper, relative to Cs-137: Nb-97 2.45, Ce-143 2.37, I-132 6.18; I-132 over Nb-97 2.53. Line-to-line ratios differ, so no common scale fits.

## Fixes
Applied: F1 background definition: continuum plus ambient only (neighbouring I-132 photopeaks are peaks, not background).
Rejected (ablation, run once each): A1a; A1b; A1c common normalisation (T1.3 relative uncertainty leaves its band; shape misfit remains).
Diagnostics not applied (no cited value): D1 last-pass irradiation (parameters not cited); D2 200 MWth (pebble count not in extract).

## T1.3 part 1 (Cs-137 relative uncertainty at the Nabielek setup, percent)
Before 7.85, after 7.85, band [4.33, 9.75]. Under the rejected normalisations: A1a 18.44, A1b 12.24, A1c 13.05.

T1.3 stays passed (relative uncertainty only; absolute counts open). gen_spectra.py, inventory.csv, response.npz and the test sets are unchanged, so the R3.2 cascade does not run. Details: ablations.json, attribution_data.json, regressions.json.
