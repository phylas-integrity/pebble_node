# Source check S1-S8 (ST.2 item 2, 2026-11-02)

**The brief's reference file `research/bums_report.md` does not exist on this machine (searched again).** Instead every value was checked against the primary source where it could be opened: S1 US 11,551,825 B2 (Google Patents text), S2 Yan et al., Chin. Phys. C 37(11) 116201 (CPC full-text PDF), S4 Yan et al. arXiv:1305.0903 (ar5iv full text), S5 ORNL/SPR-2023/2988 (full PDF from OSTI record 2434394, copy in logs/ST.2/). S3 (Mao, Sustainability 10:2883) returned HTTP 403 from MDPI for every URL; S6, S7, S8 are journal, conference-slide and NRC-ADAMS documents not opened. Verdicts: **match**, **mismatch** (source's value and location given), **not verifiable**.

## S1 US 11,551,825 B2 (Google Patents full text)
| params key | value | verdict | source text |
|---|---|---|---|
| chute_id | 65 mm | match with caveat | "an inner diameter of a sphere-passing pipe ... that relies on gravity ... is usually phi65"; the patent says its own device does not use this value (its passages are phi61). The value is a typical gravity-pipe bore quoted in the description, not a design dimension of the device. params note updated; tag kept (S1). |
| turntable_bore | 61 mm | match | "diameter d1 of the sphere-passing through hole 306 of the turntable 305 is set to be phi61" (inlet hole the same). The patent also gives the spherical element diameter as phi61. |
| counterbore_d4 | 60 mm | match | "diameter d4 of the collimating counter-bored hole 407 ... in this embodiment is 60 mm" (diameter reading confirmed). |
| beam_steel_d2, beam_steel_d3 | 15, 15 mm | match | "equivalent wall thickness of the structural steel in the collimating direction ... 15 mm or less"; d2 and d3 are 15 mm in the embodiment. |
| align_tol | 1 mm | match | "error between the position of the spherical center and the collimating detecting ray ... within 1 mm". |
| pebble_gap_min | 200 mm | match | "distance h between adjacent spherical elements must be greater than 200 mm". |
| queue_pitch | 250 mm | **mismatch** | "about 250 mm" in the patent is h as the distance from the lugs' measurement stop position to the sphere stop surface, not the adjacent-pebble spacing (which only has to exceed 200 mm). **Fixed**: tag changed from S1 to ASSUMED in params.yaml (value kept, 250 > 200 satisfies the S1 limit); derived tags and the drawing follow. |
| lug_width, inlet_passage | 30, 40 mm | match | "width d6 of the support lug and the width d7 of the sphere inlet hole passage are 30 mm and 40 mm". |
| lug_gap | 20 mm | match (minimum) | patent gives 20 mm as the minimum gap d5; note added. |
| limit_angle | 60 deg | match | "an angle of the limit points at both ends is 60 degrees". |
| (SOURCES.md text) perpendicular axes, motor and reducer in steel shield sleeve, titanium isolation hood | - | match | all stated in the patent text (hood has no dimensions given). |

## S2 Yan et al., Chin. Phys. C 37 116201 (CPC full-text PDF)
| params key | value | verdict | source text |
|---|---|---|---|
| coll_length | 540 mm | match | "A tungsten collimator of 540 mm length is installed between the spectrometer and the fuel pebble". |
| throat_dia | 3.2 mm | match | "The throat diameter of the collimator is 3.2 mm". |
| throat_to_detector | 400 mm | match | "throat being approximately 40 cm to the detector center". |
| pb_wall | 60 mm | match | "cylindrical lead chamber with 6 cm in thickness". |
| source_detector_printed | 480 | match as printed (conflict C3 stands) | "The HPGe spectrometer, being about 480 cm to the source": the paper prints 480 cm, as recorded in SOURCES.md. |
| pebble_dia, fuel_zone_dia (tagged ASSUMED) | 60, 50 mm | consistent | S2: "spherical core with 50 mm in diameter and a coating of graphite 5 mm in thickness (the total diameter is then 60 mm)". Tags left ASSUMED (user brief); S2 supports them. |

## S3 Mao, Liu, Zhang, Sustainability 10:2883 (2018)
crystal_dia 62.6, cap_dia 76, cap_wall 1, crystal_cap_gap 4, component order, steels 16MnR / Cr-45: **not verifiable** (mdpi.com returned HTTP 403 for /htm, /html and /pdf; no mirror found). The 62.6 mm crystal diameter is independently confirmed by S4.

## S4 Yan et al., arXiv:1305.0903
| params key | value | verdict | source text |
|---|---|---|---|
| crystal_len | 43 mm | match | "The cylindric HPGe crystal is 43 mm in height and 62.6 mm in diameter." |
| crystal_dia (S3 tag) | 62.6 mm | match (via S4) | same sentence. So conflict C1 is not a diameter conflict; only the S3 length and bore remain unchecked. |
| pole_dia, pole_len | 10.8, 30 mm | match | "a phi10.8 mm x 30 mm hollow copper electrical pole fed in the axial center". |

## S5 ORNL/SPR-2023/2988 (full PDF)
| params key | value | verdict | source text |
|---|---|---|---|
| bench_dose_rate | 33.5 R/h | match | "dose rate in the detector at 100 cm away from Pebble 6 was estimated to be 33.5 R/h based on a simple MCNP calculation without attenuation or collimation". |
| bench_burnup | 88.41 GWd/tHM | match | "Pebble 6 had a burnup value of 88.41 GWd/tHM" (PBMR-400 core simulation). |
| bench_cooling | 100 h | match (assumption in the report) | "The cooling time was assumed to be 100 h after the pebble's final exit from the core". |
| bench_distance | 1000 mm | match | detector 100 cm from the pebbles and 100 cm from the floor. |
| bench_neutron_rate | 10053 n/s | match | Table 6, Pebble 6, 90 GWd/tU: total 10,053.0 n/s ((alpha,n) 958.59 + SF 9,094.5). |
| bench_ss_attenuator, bench_collimator | 25.4 mm, 0.5 mm | match | "a 1 in. thick stainless-steel attenuator and a 0.5 mm diameter collimator". |
| bench_count_rate | 30 kcps | match | "total count rate is now reduced to ~30,000 counts per second" (for Pebble 3). |

## S6, S7, S8
- solid_angle_factor 1e-8, bgo_length 140, bgo_outer 210 (S6: Mao 2022, Xiao 2023/2026): **not verifiable** (journals not opened).
- s7_ops_per_day 3000, s7_passes 15, s7_discharge_burnup 90 (S7: Becker/Xia IAEA-INET, US 11,551,825): **not verifiable** (IAEA-INET document not opened). Indirect: a PSI slide set found by search states 15 to 17 passes and a 90 MWd/kgU limit burnup, consistent with 15 passes and 90 GWd/tU; this is not the S7 source.
- s8_pebbles_per_day 1020, s8_passes 6, s8_burnup 160-168 (S8: GAIN 2020 X-energy slides, ML24067A310): **not verifiable** (not opened). Indirect: the OSTI landing page of S5 says PBRs reach "on the order of 160 GWd/THM"; not the S8 source.

## Summary
Opened and compared: 29 values. Match 28 (one with a caveat: chute_id), **mismatch 1** (queue_pitch, fixed). Not verifiable: all S3 values (6 keys, plus the order and steels), S6 (3 keys), S7 (3 keys), S8 (4 keys). Tests were re-run after the fix (see STATION_LOG.md).

## report vs original: report not available

ST.2b A3 re-check: `research/bums_report.md` still does not exist (no `research/` folder in pebble_node, and a search of the Downloads tree for `bums_report*` found nothing). So there is no comparison of S1-S8 against the report, no list of report-vs-original disagreements, and no params.yaml value was moved toward either source. The primary-source verdicts above stand unchanged.
