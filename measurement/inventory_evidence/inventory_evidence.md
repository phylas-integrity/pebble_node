# Inventory evidence: benchmark dose per nuclide, Table-1 counts, and the assumed irradiation history

Observations only. Every number traces to per_nuclide.json or history.json in this directory (built from the files named below). Nothing was changed or tuned.

## 1. Benchmark pebble dose at 100 cm, per nuclide

Case: ornl_benchmark pebble: 88.41 GWd/tHM, 100 h cooling, toy scale (HM 6.95 g per pebble), 100 cm, unshielded, point, unattenuated analytic. Source: hardware_env/th1a/diagnose_bench.json (analytic, unscattered, point, unattenuated) and benchmark.json. The Monte Carlo run gives totals only, so the split below is the analytic one.

Analytic total 93.95 R/h against S5 = 33.5 R/h (ratio 2.80). Monte Carlo gate total 82.42 R/h (ratio 2.46 to S5); T1.1-nuclides-only Monte Carlo 23.16 R/h (ratio 0.69). Within the analytic total, the T1.1 set contributes 26.23 R/h (27.9%) and the screened-in short-lived set 67.72 R/h (72.1%).

| rank | nuclide | R/h | share (%) | cumulative (%) | set |
|---|---|---|---|---|---|
| 1 | La140 | 28.740 | 30.59 | 30.59 | short-lived |
| 2 | I132 | 12.275 | 13.07 | 43.66 | short-lived |
| 3 | Nb95 | 11.760 | 12.52 | 56.17 | T1.1 |
| 4 | Zr95 | 10.674 | 11.36 | 67.54 | T1.1 |
| 5 | Ru103 | 7.609 | 8.10 | 75.64 | short-lived |
| 6 | Np239 | 7.213 | 7.68 | 83.31 | short-lived |
| 7 | I131 | 2.589 | 2.76 | 86.07 | short-lived |
| 8 | Ba140 | 2.311 | 2.46 | 88.53 | short-lived |
| 9 | Cs134 | 1.687 | 1.80 | 90.32 | T1.1 |
| 10 | Rh106 | 1.111 | 1.18 | 91.51 | T1.1 |
| 11 | Te132 | 1.061 | 1.13 | 92.64 | short-lived |
| 12 | Mo99 | 0.887 | 0.94 | 93.58 | short-lived |
| 13 | Ce141 | 0.844 | 0.90 | 94.48 | short-lived |
| 14 | Ba137m | 0.654 | 0.70 | 95.17 | T1.1 |
| 15 | Tc99m | 0.629 | 0.67 | 95.84 | short-lived |

The full list of 54 nuclides is in per_nuclide.json. The top 3 account for 56.2% and the top 6 for 83.3% of the analytic total.

## 2. Table-1 counts per nuclide (R3.2 baseline)

Setup: 9.2 FIMA percent (83.85 GWd/tHM), 55 h cooling, 10 s, window 646 to 676 keV (measurement/r3_2/table1_baseline.json, attribution_data.json).

| line | nuclide | keV | paper counts | simulated counts | sim/paper | model activity (Bq/gHM, 55 h) | line-intensity-normalised, rel. to Cs-137: model/paper |
|---|---|---|---|---|---|---|---|
| nb97 | Nb97 | 657.9 | 77 | 539.0 | 7.00 | 1.641e+10 | 2.45 |
| cs137 | Ba137m | 661.6 | 103 | 293.7 | 2.85 | 1.035e+10 | 1.00 |
| ce143 | Ce143 | 664.6 | 12 | 80.7 | 6.73 | 4.267e+10 | 2.37 |
| i132 | I132 | 667.7 | 150 | 2628.0 | 17.52 | 8.035e+10 | 6.18 |
| background | continuum | 646-676 | 155 | 467.2 | 3.01 | | |

Window total 4008.6 simulated counts: four photopeaks 3541.4, defined background 467.2, other nuclides (continuum plus peaks) 313.4. Largest continuum contributors in the window: La140, I132, I133, Te131m, Rh106, Eu156, Cs136, Zr97. Ratios span 2.85 to 17.52; geometric mean of the four peak ratios 6.96.

## 3. Last-pass irradiation history the inventory assumes

| quantity | assumed value | code |
|---|---|---|
| specific power | 85.65 W/gHM, constant (250 MW over 420000 pebbles of 6.95 g) | measurement/inventory.py:34, 35, 36, 42 |
| irradiation duration | T = B x 8.64e7 / P_SPEC: 1032.3 days at 88.41 GWd/tHM (benchmark), 979.1 days at 83.85 GWd/tHM (Table 1) | measurement/inventory.py:43, 157; measurement/short_lived.py:194, 210 |
| number of passes | 1 (one continuous irradiation; no pass structure, no out-of-core time between passes) | measurement/short_lived.py:188-198 |
| last pass | not modelled separately; fission rate at discharge from the T1.1 depletion, scaled to P_SPEC | measurement/short_lived.py:136-150 (phi at line 147) |
| cooling | 100 h (benchmark), 55 h (Table 1), starting at the end of the single irradiation, analytic Bateman decay | measurement/short_lived.py:284-293; measurement/gen_spectra.py:186-189, 314 |

The repo states this is an approximation (measurement/sources_T1_3.md:87): "a real pebble has about 15 passes with a varying power history and the last pass differs". measurement/sources.md:33 lists 15 passes at 70.5 days average residence, 1057.5 days in total, against the model time of 1032.3 days at 88.41 GWd/tHM.

D1 last-pass diagnostic (measurement/r3_2/ablations.json, code measurement/r3_2/run_r3_2.py:141-155; not applied): best fit T_last = 47.5 h, r = 0.529, log spread 0.167. Parent half-lives used: Nb-97 parent 16.75 h, Ce-143 33.04 h, I-132 parent 76.90 h. The fit is to the Table-1 counts, not to a published history.

## 4. Published histories (verbatim)

### ORNL/SPR-2023/2988 (logs/ST.2/ornl_spr_2023_2988.pdf, 78 pdf pages; printed page number = pdf page minus 2)

- passes (pdf p. 36): "in the multi-pass scheme adopted in the PBMR-400, a pebble passes the core six times on average before achieving a burnup of 90 GWd/tHM and then being retired as spent fuel."
- transit and inter-pass time (pdf p. 40): "the uncertainties of the pebble transit time (±2 days) and pebble power (±2%) were considered at each pass. The average transit time was about 152.4 days and was calculated considering the target burnup value of 90 GWd/tHM. After each pass, a non-irradiation (cooling) time of 4.5 days is considered based on the expected operational practice."
- power (pdf p. 39): "The pebbles generated the highest average power in the first pass and gradually decreased with the number of passes."
- Pebble 6 (pdf p. 45): "The pebbles represent pebbles that have had three or six passes through the core, referred to as Pebble 3 and Pebble 6, respectively."
- burnup (pdf p. 45): "Pebble 6 had a burnup value of 88.41 GWd/tHM."
- cooling (pdf p. 45): "The cooling time was assumed to be 100 h after the pebble's final exit from the core when the gamma measurements were simulated (based on the non-irradiation period when each pebble is at the bottom of the core outside the neutron flux)."
- dose (pdf p. 49): "The dose rate in the detector at 100 cm away from Pebble 6 was estimated to be 33.5 R/h based on a simple Monte Carlo N-Particle Transport calculation without attenuation or collimation applied"
- heavy metal (pdf p. 11): "Based on an initial loading of approximately 9 g total uranium at an enrichment of 9.6%"

Numeric specific power: not stated in the text (per-pass power is shown only in Figure 11, an image titled Average pebble power in each pass from the simulation; no number in the extracted text). Reactor thermal power: not stated in the text for PBMR-400.

Derived here, not stated by the study: 6 passes x 152.4 days = 914.4 days of irradiation, 4.5 days out of core after each of the first five passes (22.5 days in total); mean specific power 98.43 W/gHM for 90 GWd/tHM and 96.69 W/gHM for 88.41 GWd/tHM, a ratio of 1.129 to the assumed P_SPEC. The assumed single irradiation for 88.41 GWd/tHM is 1032.3 days.

### Nabielek, Liu, Liu (HTR 2018-0034, measurement/refs/Nabielek_Liu_Liu_HTR2018-0034.pdf, 6 pdf pages)

The 2020 NED paper is not in the repo; the 2018 paper (same authors and result per NABIELEK_2018_extract.md) is quoted.

- reactor and cooling (pdf p. 2): "The Siemens-Interatom 200 MWth MODUL1 employs a Ge gamma measurement system with 55h cooling time and 10s measurement time"
- multi-pass (pdf p. 1): "HTRs with a multi-pass system of spherical fuel element circulation need a fast and efficient burn-up measurement."
- final burnup (pdf p. 2): "The data here represent the reference case for the 9.2% FIMA final burnup spherical fuel element."
- burnup distribution (pdf p. 4): "When having completed all core passages, fuel elements will have a distribution of burnups given by 9.2 ± 0.4% FIMA one-sigma standard deviation18."

Irradiation power, duration, number of passes, last pass: not stated.

## 5. Comparison (assumed versus published, no fixes proposed)

| assumed quantity | assumed | published | source |
|---|---|---|---|
| number of passes | 1 continuous irradiation | 6 passes (PBMR-400); Nabielek: not stated | ORNL pdf p. 36 |
| irradiation time to 88.41 GWd/tHM | 1032.3 days | 914.4 days of irradiation (6 x 152.4) plus 22.5 days out of core, derived | ORNL pdf p. 40 |
| specific power | 85.65 W/gHM (250 MW HTR-PM) | not stated; derived mean 96.69 W/gHM; per-pass power only in Figure 11, highest in pass 1 and decreasing | ORNL pdf p. 39 |
| cooling for the benchmark | 100 h from end of irradiation | 100 h after final exit | ORNL pdf p. 45 |
| inter-pass out-of-core time | none | 4.5 days after each pass | ORNL pdf p. 40 |
| reactor for Table 1 | specific power from 250 MWth HTR-PM | 200 MWth MODUL | Nabielek pdf p. 2 |
| Table-1 cooling | 55 h | 55 h | Nabielek pdf p. 2 |
| heavy metal per pebble and enrichment | 6.95 g, 8.6 percent | approximately 9 g U, 9.6 percent (PBMR-400) | ORNL pdf p. 11 |
| last-pass irradiation | whole irradiation at P_SPEC; D1 fit (not applied) T_last 47.5 h, r 0.529 | neither source states a last-pass duration or power | |
