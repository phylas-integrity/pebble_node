# Materials and cross-section data (station OpenMC model)

Densities per the user's brief (g/cm3): graphite 1.75, steel 7.85, W 19.3, Pb 11.35, Al 2.70, Ge 5.32, concrete 2.30. Air 1.205e-3.

| material | composition (mass fraction) | density | source |
|---|---|---|---|
| graphite (pebble shell and fuel zone) | C 1.0 | 1.75 | brief; fuel zone = graphite, U and fission-product mass neglected (ASSUMED) |
| steel (chute, turntable, flange, can, cabinet) | Fe 0.985, Mn 0.010, C 0.005 | 7.85 | density per brief; composition ASSUMED generic carbon steel (S3 names 16MnR, Cr-45 without composition) |
| tungsten (collimator) | W 1.0 | 19.3 | brief (pure-W value; real collimator alloys are lighter) |
| lead (chamber) | Pb 1.0 | 11.35 | brief |
| aluminium (end cap) | Al 1.0 | 2.70 | brief |
| germanium (crystal) | Ge 1.0 | 5.32 | brief |
| concrete (ordinary) | H .010, O .532, Na .029, Mg .002, Al .034, Si .337, K .013, Ca .044, Fe .014 | 2.30 | NIST STAR "Concrete, Ordinary" composition (NBS Report / PNNL-15870 Compendium); density per brief |
| air | C .000124, N .755268, O .231781, Ar .012827 | 1.205e-3 | NIST STAR "Air, Dry (near sea level)" |
| void | Ge-crystal pole bore, Al-cap interior | - | modelled empty |

## Photon data
- Source: ENDF/B-VIII.0 photo-atomic (`ENDF-B-VIII.0_photoat.zip`) and atomic relaxation (`ENDF-B-VIII.0_atomic_relax.zip`) from https://www.nndc.bnl.gov/endf-b8.0/zips/, downloaded 2026-11-02 to `C:\pn_data\endf` (outside git).
- Converted with `openmc.data.IncidentPhoton.from_endf` (script `build_photon_lib.py`, run in docker image `openmc/openmc:latest`, OpenMC python venv 3.12) for H, C, N, O, Na, Mg, Al, Si, K, Ca, Mn, Fe, Ar, Ge, W, Pb. Library: `C:\pn_data\photon_lib\cross_sections.xml`.
- OpenMC will not expand an element without neutron nuclides in the library, so placeholder neutron files (flat 1 b elastic, 294 K, correct atomic weight ratio) were written for the natural isotopes. They are never sampled: transport is photon-only (`settings.photon_transport = True`, fixed source, photon source particles). Do not use this library for any neutron calculation.
- Photon cutoff 10 keV. Smoke source: point, isotropic, 661.657 keV (Cs-137/Ba-137m line), 1e5 photons (10 batches x 1e4), 2 threads.

## NIST XCOM attenuation at 661.657 keV (basis of the mu_x line-of-sight audit)

Source: NIST XCOM, Photon Cross Sections Database (M. J. Berger et al., https://physics.nist.gov/PhysRefData/Xcom/html/xcom1.html). Query: Element option, one query per element via https://physics.nist.gov/cgi-bin/Xcom/xcom3_1-t with additional energy 0.661657 MeV, output "all quantities in cm2/g", fetched 2026-11-02; the raw pages are saved in `refs/xcom/Z<Z>.html` and parsed by `xcom_table.py` into `xcom_table.json`. The column used is TOTAL ATTENUATION WITHOUT COHERENT SCATT. (the with-coherent column is listed for reference). Mixtures: mu/rho = sum of mass fraction x element mu/rho (mass fractions as in the table above; the concrete fractions sum to 1.015 and are normalised); mu_i = mu/rho x density.

Per element:

| element | Z | total without coherent (cm2/g) | total with coherent (cm2/g) |
|---|---|---|---|
| H | 1 | 0.1531 | 0.1532 |
| C | 6 | 0.07709 | 0.07718 |
| N | 7 | 0.07712 | 0.07723 |
| O | 8 | 0.07713 | 0.07727 |
| Na | 11 | 0.0738 | 0.07405 |
| Mg | 12 | 0.07617 | 0.07647 |
| Al | 13 | 0.07435 | 0.07468 |
| Si | 14 | 0.07693 | 0.07731 |
| Ar | 18 | 0.06962 | 0.07014 |
| K | 19 | 0.07512 | 0.07574 |
| Ca | 20 | 0.0772 | 0.07788 |
| Mn | 25 | 0.07075 | 0.07166 |
| Fe | 26 | 0.07248 | 0.07348 |
| Ge | 32 | 0.06947 | 0.07083 |
| W | 74 | 0.09227 | 0.09782 |
| Pb | 82 | 0.1035 | 0.1102 |

Per material (the mu_i used in `los_audit.md`; `tests/test_station.py::test_f` reads this table):

| material | mu/rho without coherent (cm2/g) | density (g/cm3) | mu_i (1/cm) |
|---|---|---|---|
| graphite | 0.07709 | 1.75 | 0.13491 |
| steel | 0.072486 | 7.85 | 0.56901 |
| tungsten | 0.09227 | 19.3 | 1.7808 |
| lead | 0.1035 | 11.35 | 1.1747 |
| aluminium | 0.07435 | 2.7 | 0.20075 |
| germanium | 0.06947 | 5.32 | 0.36958 |
| concrete | 0.077535 | 2.3 | 0.17833 |
| air | 0.077026 | 0.001205 | 9.2816e-05 |
| void | 0 | 0 | 0 |
