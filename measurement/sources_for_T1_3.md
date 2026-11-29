# Notes for T1.3 (burnup measurement), collected during T1.1

Verified in a retrieved document:
- INET HTR-10 spent fuel element slides (Chen Xiaotong, INET, IAEA event 321, 2022-09-18; https://conferences.iaea.org/event/321/contributions/25182/attachments/13254/20502/HTR-10%20SFE_CHEN%20Xiaotng_INET_2022.9.18.pdf, text in logs/T1.1/inet_htr10.txt):
  - BUMS (burnup measurement system) in a hot cell: HPGe detector, collimator, penetrating sleeve, shielding blocks, sealing window, rotating stage holding the spherical fuel element (slide "Deconsolidation & Measurement").
  - Spectra of three elements (P1, P2, P3) first collected with the BUMS before unloading from HTR-10, then in the hot cell (lower background, longer live time than at the reactor).
  - Burnup from Cs-137: BU = A137(t_irr) / (gamma137 N_HM (1 - exp(-lambda137 t_irr))) / lambda137, reduced in the slide to BU = 1.7023e-12 * A137 [fissions per initial metal atom (FIMA), A137 in Bq at end of irradiation]; lambda137 = 7.3021e-10 1/s; gamma137 = 0.0634 (HTR-10); N_HM = 1.2689e22 initial heavy-metal atoms.
  - Non-destructive to destructive Cs-137 activity ratio N/D across the elements: 0.92 to 1.09 per their text, which says this range covers most values of their Table 3 (Table 3 entries: P1 S 1.03, M 0.72, I 0.92; P2 S 1.05, M 2.74, I 1.11; P3 S 1.06, M 1.12, I 1.07).
  - Burnup measured by Cs-137 gamma spectrometry compared well with mass-spectrometric burnup from uranium nuclides (their conclusions).
- Not stated in this document: count time, cooling time, 662 keV relative standard deviation, detector efficiency. Those values are NOT available from this source; do not assume.

Search-extract only (not verified in a document I could open):
- OSTI 822595 abstract (found in search): absolute Cs-137 activity method has burnup uncertainty about +-40 percent at beginning of life to about +-10 percent at end of life because of spectral interference and the need for absolute calibration; the Np-239/I-132 ratio gives about +-3 percent over the pebble lifetime. https://www.osti.gov/biblio/822595
- Older simulation: 662 keV Cs-137 line is close to the intense 658 keV Nb-97 line (interference). (search extract, source not opened)
- Nabielek 2020's Cs-137 counting uncertainty (+-6.5 percent at 9.2 percent FIMA) could NOT be found or verified. Treat as unsourced until the paper is located.
- Zhang, Li, Fang 2008 (S3 in sources.md): Pu-239 contributes 27.2 percent of Cs-137 and 23.2 percent of Cs-134 at 80 GWd/tHM, so burnup from Cs-137 activity needs a Pu-239 correction.

## Added by T1.2 (detector response)
- Use `from measurement import response as R; r = R.response('hpge')` (K[line_bin, out_bin], eff_total, eff_peak, fwhm, tau); `R.geometry(det, d_cm)` for solid angle; `R.dead_time_measured`. Details and limits in measurement/response_report.md.
- 256 bins over 2 MeV (7.8 keV) cannot resolve HPGe peaks (about 2 keV) or Zr-95/Nb-95 724/757/766 keV as separate lines; `response(det, n_bins=...)` supports finer grids.
- HPGe FWHM model is valid only about 430 to 1750 keV (fit to a 44 percent ORTEC detector's calibration, arXiv:2308.05630 Tables III/IV).
- Model HPGe continuum is about four times weaker than the cited peak-to-Compton (62:1 to 64:1); treat Compton continuum amplitude as uncertain. Backscatter bump weight BS_FRAC = 0.10 is an unsourced placeholder.
- The INET BUMS HPGe detector's own efficiency, FWHM and dead time remain unavailable (not in the IAEA slides); the 44 percent detector is a stand-in.
