# T1.3 summary (attempt 5, rework 4: paper setup and paper estimator)
Pre-registered (sources_T1_3.md REWORK 4 F1-F8): HPGe, 9.2 FIMA percent, 55 h, 10 s, 15 kcps measured cap, 4096 bins, FWHM 1.98 keV (sensitivity 1.8), LS of 4 lines + 2:1 step at 668 keV, window 646-676, 10000 draws.
Table-1 ratios model/paper: Nb-97 7.00, Cs-137 2.85, Ce-143 6.73, I-132 17.52, background 3.01 (generator not tuned; Ce-143 is in the list).
Part 1: 7.80 percent (bias -12.59, SD/true 6.82) PASS in [4.33, 9.75]; 1.8 keV: 8.46; 256-bin ML: 14.02 (paper LS at 256 bins is degenerate). 0.66/sqrt(N137): 3.85 with model N137, 6.50 with 103.
Part 2: 4.21 percent (bias -12.63) FAIL (< 3). acceptance.passed = false.
Caveat: the part-1 pass is not a validation; model counts are 2.9x (Cs-137) to 17.5x (I-132) the paper's, errors cancel.
