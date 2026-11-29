# T1.2 Detector response (toy scale)

Code: measurement/response.py. Arrays: measurement/response.npz (prefixes nai_ and hpge_). Numbers: results/T1.2.json. Figure: measurement/figs/T1_2_response.png. Sources: measurement/sources_T1_2.md.

## Result
Acceptance (FWHM at 661.657 keV within 10 percent of the cited value, each detector): passed.

| detector | model FWHM at 661.657 keV | cited target | relative error |
|---|---|---|---|
| NaI(Tl) 3x3 in | 46.64 keV (7.05 percent) | 7.0 percent = 46.32 keV (Scionix, 76 x 76 mm) | +0.69 percent |
| HPGe coaxial, 44 percent | 1.977 keV | 1.987 keV (interpolated between cited calibrated points) | -0.50 percent |

How the comparison avoids circularity.
- NaI: the fit uses only the 122 and 1332 keV points of the ScintIQ note. The 662 keV targets (Scionix 7.0 percent; the ScintIQ 7 percent is a second, consistent value) are not fitted. The X-ZLAB 3x3 in specification (ceiling 7.5 percent) is also met.
- HPGe: the fit uses 432.67, 535.61, 814.98 and 1750.50 keV. The two calibrated points that bracket 662 keV (602.33 and 685.57 keV) are held out; the model gives 1.927 and 1.997 keV against the cited 1.93 and 2.01 keV. The 662 keV target is their linear interpolation.

## Models
Energy grid: 256 bins, 0 to 2000 keV (edges E_edges, 257 values; bin width 7.8125 keV). `response(det, n_bins=..., e_max=...)` accepts finer grids. At 256 bins the HPGe peak (about 2 keV wide) is inside one bin; use a finer grid if peak shape matters.

FWHM(E).
- NaI: FWHM = a + b sqrt(E), a = -16.92 keV, b = 2.471 keV^0.5, from two cited points. Below 122 keV the ratio FWHM/E is held at its 122 keV value. Between 122 and about 190 keV the fitted R = FWHM/E rises slightly above the cited 8.5 percent (non-monotonic); this is outside the lines of interest (600 to 800 keV).
- HPGe: FWHM^2 = w0^2 + b^2 E (Knoll's electronic-noise plus Fano-statistics form), w0^2 = 1.740 keV^2, b^2 = 0.003277 keV. Valid 430 to 1750 keV (fit range). Extrapolation to 122 keV gives 1.46 keV, which does not match the warranted 0.87 keV of an ORTEC GEM40 (a different detector with a much lower noise term); do not use this model below about 430 keV.

Intrinsic efficiency (on axis).
eps_tot(E) = 1 - exp(-mu x), mu = rho (tau + sigma_incoh + kappa) with the NIST XCOM mass coefficients (log-log interpolation), x = crystal length (NaI 7.62 cm; HPGe 6.45 cm minus the 0.07 cm dead layer = 6.38 cm). Coherent scattering is dropped (negligible energy deposit). No window or housing attenuation, no coaxial hole, no K x-ray escape. At 661.657 keV: eps_tot = 0.8745 (NaI) and 0.9055 (HPGe).

Full-energy peak efficiency. A first interaction is photoelectric (fraction tau/mu), Compton (sigma/mu) or pair (kappa/mu; pair events are assumed fully absorbed, which only matters above 1022 keV). After a Compton scatter the scattered photon (energy E - T) is fully absorbed with probability fa(E - T), where fa solves
fa(E) = q(E) [ f_pe + f_pair + f_c <fa(E - T)>_KN ], q = 1 - exp(-mu rho l_int), l_int = 2.25 V/S.
This is a multi-scatter-in-crystal approximation (sources U2). Result at 661.657 keV: eps_peak = 0.5867 (NaI), 0.4764 (HPGe); peak-to-total 0.671 and 0.526.

Compton kernel K[line_bin, out_bin]. For a line at the centre of line_bin:
- photopeak: Gaussian at E, sigma = FWHM / (2 sqrt(2 ln 2)), mass f_pe + f_pair + f_c <fa>;
- continuum: Klein-Nishina electron-energy spectrum dsigma/dT proportional to 2 + s^2/(a^2 (1-s)^2) + s/(1-s) (s - 2/a), s = T/E, a = E/mc^2, for T up to the Compton edge E 2a/(1+2a) (477.3 keV for 661.657 keV), weighted by the probability the scattered photon escapes (1 - fa), broadened by FWHM(T). The normalisation is checked against the closed-form Klein-Nishina total cross section (tests);
- backscatter bump: scattered photon absorbed after scattering by 90 to 180 degrees, output energy E' = E - T with T between E a/(1+a) and the Compton edge; the 180 degree end E/(1+2a) is 184.3 keV for 661.657 keV; shape is the Klein-Nishina weight; amplitude BS_FRAC = 0.10 of the continuum mass (UNSOURCED placeholder, sources U1);
- each row is scaled to eps_tot (rows sum to eps_tot). The largest row rescaling is 0.2014 (NaI, lines near 2 MeV, where the Gaussian tail leaves the grid) and 0.0005 (HPGe).

Known limitation. The model peak-to-Compton ratio (1332.5 keV line, plateau 1040 to 1096 keV) is 25.6 for NaI and 262.5 for HPGe. The cited HPGe values are 62:1 (GEM30, measured) and 64:1 (GEM40 minimum warranted), so the model continuum under HPGe lines is about four times too weak. It was not tuned to the cited ratio. T1.3 should treat the continuum amplitude as uncertain.

Dead time (non-paralyzable). m = n / (1 + n tau), inverse n = m / (1 - m tau). tau = 22 microseconds for NaI (electronics class, Chen and Chu, 5 x 5 cm crystal) and 16 microseconds for HPGe (DSPEC-50). At n = 10000 per second the measured rate is 8196.7 (NaI) and 8620.7 (HPGe) per second.

Geometry. A point source on the axis at distance d from a disk of radius r (NaI 3.81 cm, HPGe 3.25 cm):
Omega / 4 pi = (1 - d / sqrt(d^2 + r^2)) / 2, with far-field limit r^2 / (4 d^2). The pebble (radius 3 cm, uniform emission, no self-attenuation) is averaged numerically over its volume, centre at distance d from the face. At d = 20 cm: NaI point 0.008833, far-field 0.009073, pebble 0.008833; HPGe point 0.006474, far-field 0.006602, pebble 0.006474. The far-field formula is a few percent high at 20 cm and agrees to under one percent at 50 cm. The pebble average equals the point value to better than 0.01 percent at these distances. Count rate for a line = activity x branching x geometry x eps_peak (the intrinsic efficiencies above are on axis; path-length variation across the face is neglected).

## Not modelled
Source self-attenuation and pebble scatter, shielding or collimator, chute materials, window and housing, K x-ray escape (matters below about 100 keV for NaI), summing coincidences, pile-up distortion of the spectrum shape, low-energy tailing in HPGe, light-yield non-linearity.
