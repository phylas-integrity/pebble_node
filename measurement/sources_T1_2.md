# Sources for T1.2 (detector response). All documents below were opened in this task unless marked "snippet".

Local copies: logs/T1.2/dl/ (PDF and text), XCOM tables in measurement/data/xcom_NaI.csv and xcom_Ge.csv.

## NaI(Tl) 3x3 in
- N1 Resolution points (fit): Berkeley Nucleonics ScintIQ technical note "Energy Resolution in Scintillation Detectors", https://www.berkeleynucleonics.com/docs/article-scint-energy-resolution-explained.html, Figure 2 caption: "The datasheet points are 8.5, 7 and 5.5 percent for NaI(Tl) ... at 122, 662 and 1332 keV". Crystal size is not stated there. The 122 keV (8.5 percent) and 1332 keV (5.5 percent) points are used in the fit; the 7 percent at 662 keV is NOT used in the fit.
- N2 Comparison target at 662 keV: Scionix "Tutorial of scintillation detectors" (https://scionix.nl/wp-content/uploads/2022/09/Tutorial-of-SCIONIX-scintillation-detectors-2018-3-.pdf), section 2.d Peak-to-valley ratio: "A good P/V ratio for a 76 x 76 mm NaI(Tl) crystal is 10:1. This is equivalent to an energy resolution of 7.0% at 662 keV." Target is 7.0 percent.
- N3 Ceiling check: X-ZLAB 3x3 in NaI(Tl) product page (https://www.x-zlab.com/product/3x3-naitl-detector/): "<7.5%@662keV(Cs-137)", "Dia. 3x3 inch NaI(Tl) crystal". Used for crystal size (3 in diameter, 3 in length) and the 7.5 percent ceiling.
- N4 Density 3.67 g/cm3: Luxium (Saint-Gobain) "NaI(Tl) and Polyscin NaI(Tl) Sodium Iodide Scintillation Material" data sheet, Properties table.
- N5 Dead time 22 microseconds: C. Y. Chen and R. Y. L. Chu, "Can a Detector in Live-Time Mode Give a True Count Rate?", J Nucl Med Technol 18:38 (1990), https://tech.snmjournals.org/content/18/1/38.full.pdf, Results: "The deadtimes of the NaI(Tl) crystal detector system in the real-time and live-time modes are 22 usec and 1.5 usec" (two-source method, nonparalyzable system, Knoll eq.). Caveat: that was a 5 x 5 cm crystal on an early PC-card MCA, so this is an electronics-class value, not the 3x3 in system.
- Not sourced: 3x3 in NaI relative efficiency or peak-to-total from a document (the model computes them).

## HPGe coaxial (44 percent relative efficiency)
- H1 Calibrated FWHM points and detector: S. Kim, C. J. Martoff, M. Dion, D. Glasgow, arXiv:2308.05630, Sec. II ("44% relative efficiency, ORTEC p-type coaxial HPGe detector with an aluminum end cap"), Sec. IV (crystal 6.5 cm diameter, 6.45 cm length "based on published ORTEC documents", 0.07 cm dead layer, 0.1 cm Al window), Tables III and IV column "Calibrated FWHM" (keV): 1.76 at 432.67 keV, 1.87 at 535.61, 1.93 at 602.33, 2.01 at 685.57, 2.12 at 814.98, 2.73 at 1750.50. (Row labels in the text extraction are garbled for the first row; only energies and calibrated FWHM are used.) 662 keV comparison target = linear interpolation between the 602.33 and 685.57 keV calibrated points, which are held out of the fit; the fit uses the other four points.
- H2 Density 5.323 g/cm3: NIST X-ray mass attenuation coefficients, Table 1 (https://physics.nist.gov/PhysRefData/XrayMassCoef/tab1.html), Z = 32.
- H3 Dead time 16 microseconds: S.-C. Liu et al., arXiv:2111.05983, Table XII "Pulse generated dead time (usec) 16" and text "The electronic spectrometer follows the non-paralyzable model" (ORTEC DSPEC-50 with HPGe detector).
- H4 Cross-checks only (not used in fit or acceptance): ORTEC GEM series Product Configuration Guide (https://www.ortec-online.com/-/media/ametekortec/brochures/g/gem.pdf), warranted specification table: GEM40: 0.87 keV at 122 keV, 1.8 keV at 1.33 MeV (maximum), peak-to-Compton 64:1 (minimum); GEM50: 0.90, 1.9, 66:1. Dokania et al. arXiv:1311.4779: GEM75 (about 70 percent) 0.75 keV at 122.1 keV and 1.84 keV at 1115.5 keV. Thakur et al. arXiv:2308.11725: GEM30 (33 percent) 1.72 keV at 1332.5 keV (typical), peak-to-Compton 62:1.

## Physics inputs
- X1 NIST XCOM (https://physics.nist.gov/cgi-bin/Xcom/xcom3_1 for Ge, xcom3_2 for NaI), retrieved 2026-11-02; photoelectric, incoherent, pair, total without coherent (cm2/g).
- X2 Electron rest energy 510.99895 keV, CODATA 2018.
- X3 Klein-Nishina electron-energy spectrum, Knoll, Radiation Detection and Measurement (textbook, formula from memory of the standard form, verified numerically in tests against the closed-form Klein-Nishina total cross section; Knoll was not opened in this task).
- X4 Pebble radius 3 cm: task brief assumption. Chute distance d: free input, T1.3 chooses.

## Unsourced modelling parameters (flagged)
- U1 BS_FRAC = 0.10: fraction of the Compton-continuum mass moved to the backscatter bump. No source; the bump position and shape are derived (kinematics and Klein-Nishina over scattering angles 90 to 180 degrees), the amplitude is a placeholder that T1.3 may sweep.
- U2 Interior escape path l_int = 2.25 V/S (uniform sphere value 3R/4 with V/S = R/3) used for the scattered-photon absorption probability; a geometric approximation, not from a document.
