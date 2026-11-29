# TH.1a REPORT: STOPPED at the ornl_benchmark gate

Scale: toy. Result files: benchmark.json, results_TH_1a.json, diagnose_bench.json, analytic_bench.json, source_88p41_100h.json.

## Result

Pebble alone at 88.41 GWd/tHM and 100 h cooling, air tally sphere at 100 cm, concrete floor 100 cm below. Exposure rate 82.4 R/h (0.723 Gy/h air kerma, rel_err 0.015, 10000000 histories) against S5 33.5 R/h. Ratio sim/S5 = 2.46, outside [0.5, 2.0]. Per the close-out brief this is a stop condition: no station case (P1-P5, P4b), no weight-window regeneration and no TID were run. Nothing was tuned to land inside the band.

## Source (pre-registered before the run)

All discrete gamma lines of the T1.3 line table (measurement/gen_spectra.py line_table): 784 lines from 54 radiating nuclides, ENDF/B-VIII.0 decay sublibrary, 50 keV to 2000 keV, at least 0.1 percent per decay (cut-off is a modelling choice of T1.3, not sourced). Activities from measurement/inventory.py (T1.1, one-group depletion, ENDF/B-VIII.0) plus measurement/short_lived.py (T1.3 rework 2 set, 100 h cooling). Total 1.1999e+13 photons/s per pebble. Heavy metal 6.95 g per pebble (INL Virtual Test Bed, second-hand, S2 in measurement/sources.md). Source sampled uniformly in the 50 mm fuel zone, graphite 60 mm pebble. Dose: track-length flux weighted by E times NIST mu_en/rho of air (https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/air.html, saved in refs/), 1 R = 0.00877 Gy air kerma. Unscattered point-source check (analytic_bench.json): 93.9 R/h, so the transport result is consistent with the source (ratio of transport to point value 0.88: self-attenuation and floor scatter).

## Diagnosis (attribution only)

Unscattered air kerma by radiating nuclide (diagnose_bench.json): the short-lived fission products added in T1.3 rework 2 contribute 67.7 R/h of 93.9; the nuclides of the T1.1 inventory alone contribute 26.2 R/h. Largest labels (R/h): La140 28.7, I132 12.3, Nb95 11.8, Zr95 10.7, Ru103 7.6, Np239 7.2.
A transport run with only the T1.1 nuclides (57 lines, 2.4270e+12 photons/s) gives 23.2 R/h, ratio 0.69. This is a DIAGNOSTIC and not the gate: it omits La-140, I-132, Ru-103, Np-239 and other nuclides that are physically present at 100 h, so landing in the band that way would be by omission. The overshoot of the full source is therefore most likely not a transport error but one of: (a) the T1.3 short-lived activities (an approximate irradiation model Z2) are too large, mainly La-140 and I-132; (b) S5 may be for a different heavy-metal loading or a different discharge definition (its inventory, cooling definition and whether the 33.5 R/h counts only a fraction of the pebble's lines are not stated in the material available here); (c) unsourced line cut-off and no check against ORIGEN. The factor is 2.46, not a large miss; resolving it needs the S5 source inventory.

## Not done

Station cases, weight windows for this spectrum (the post-A2 windows were built for 661.657 keV and would need regeneration), P1-P5/P4b dose rates in Si, 20-year TID: not run because of the gate. Assumptions that were to be recorded for the station step (pebble state at the station, queue state, occupancy) are not decided.
