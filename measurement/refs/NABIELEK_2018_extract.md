# Extract: Nabielek, Liu, Liu, "Burnup Measurement Error Analysis of HTR Fuel Using Ab-initio Monte-Carlo Simulations",
# Proceedings of HTR 2018, Warsaw, 8-10 Oct 2018, paper HTR 2018-0034 (measurement/refs/Nabielek_Liu_Liu_HTR2018-0034.pdf).
# Supplied by the user 2026-11-02. Same authors and result as the "Nabielek 2020" NED reference in the plan.

- Abstract: 55 h cooling, 10 s measurement; one-sigma relative statistical uncertainty +-6.5% at 9.2% FIMA (200 MWth MODUL)
  with traditional gamma systems; limited by short measurement time and interference of neighbouring peaks; first analysis with
  a La-140 Compton shoulder near the Cs-137 peak. Longer cooling/measurement, higher count rate, narrower peaks -> 2-3%.
- p.2: MODUL uses a Ge gamma system, 55 h cooling, 10 s measurement; count rate limited to less than 15 kcps (1990s technology).
- p.2 Table 1 (9.2% FIMA reference element, peak counts after 55 h cooling and 10 s measurement):
  Nb-97 657.9 keV (T1/2 16.8 h, lambda 1.15e-05 /s): 77 counts
  Cs-137 661.6 keV (30.1 a, 7.30e-10 /s): 103 counts
  Ce-143 664.6 keV (1.38 d, 5.83e-06 /s): 12 counts
  I-132 667.7 keV (3.2 d, 2.51e-06 /s): 150 counts
  La-140 867.8 keV (1.7 d, 4.78e-06 /s): Compton edge at 668 keV
  Background: 155 counts in 646-676 keV including the La-140 Compton shoulder at 668 keV; horizontal background with a
  relative 2:1 step at the La-140 Compton edge.
- p.2: four photopeaks with FWHM = 1.8 keV (varied 1-2.5 keV in the code).
- p.3: estimator = linear least-squares fit of peak and background areas, peak positions and widths fixed a priori
  (spectrometry, not spectroscopy). Peaks Gaussian (normal RNG), background uniform RNG. 50,000 MC runs -> 6.5% (Fig. 5).
- p.3-4: relative error approximately 0.66 / sqrt(N137) (Fig. 6). 10 -> 100 s gives 2-3%; 90 kcps has an equal effect (Fig. 7).
- p.4 Fig. 8: error vs FWHM, about 5.7% at 1.0 keV, about 6.3% at 1.6-1.8 keV, about 7.1% at 2.5 keV (read from plot).
- Fig. 3/4: synthetic and simulated spectra 645-680 keV with about 0.5 keV per channel (read from the plotted points).
- p.2: HTR-10 spheres burnup determined with a statistical uncertainty of about 1% (Xia, Li, Wu, ICONE18-29300, 2010).
- No detector size, distance or collimator is given; the setup is defined by the count-rate cap and the Table 1 peak counts.
