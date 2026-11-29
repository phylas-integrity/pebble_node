# Sources S1..S8

ST.2 source check (2026-11-02): research/bums_report.md does not exist on this machine, so the values were checked against the primary sources that could be opened (see source_check.md): S1 Google Patents text, S2 CPC full text PDF, S4 arXiv full text, S5 ORNL/SPR-2023/2988 PDF from OSTI. S3, S6, S7, S8 could not be opened (MDPI returns 403; others paywalled or not attempted) and remain per the user's brief.

- S1  US 11,551,825 B2 (Tsinghua, 2023): sphere-pipe ID phi65; turntable/inlet hole phi61; collimating counter-bore d4 = 60 mm; steel in beam path d2 = d3 = 15 mm (<=15 mm equivalent); pebble-centre alignment <=1 mm; adjacent-pebble spacing >200 mm, design ~250 mm; lug width 30, gap 20, inlet passage 40 mm; 60 deg limit angle; inlet axis and collimating axis intersect perpendicularly; motor and reducer in a steel shield sleeve; titanium isolation hood with magnetic drive.
- S2  Yan et al., Chinese Physics C 37(11) 116201 (2013): W collimator 540 mm, throat 3.2 mm, throat ~400 mm from detector centre; cylindrical Pb chamber 60 mm thick; source-detector distance printed "480 cm", treated as 480 mm (CONFLICT, recorded as C3).
- S3  Mao, Liu, Zhang, Sustainability 10:2883 (2018): HTR-10 HPGe p-type 30%, crystal 62.6 mm dia, Al end-cap 76 mm dia, 1 mm walls, 4 mm crystal-to-cap gap; component order elevator -> collimator -> sealing flange -> lead chamber -> HPGe; structural steels 16MnR and Cr-45 (no thicknesses).
- S4  Yan et al., arXiv:1305.0903: crystal 62.6 x 43 mm, hollow Cu pole phi10.8 x 30 mm (CONFLICT with S3 on length/bore; 43 mm length used, C1).
- S5  ORNL/SPR-2023/2988: 33.5 R/h at 100 cm from an unshielded 88.41 GWd/tHM pebble at 100 h cooling; 10,053 n/s per pebble at 90 GWd/tU, 100 h; 1 in. SS attenuator + 0.5 mm collimator -> ~30 kcps.
- S6  Mao et al., Appl. Radiat. Isot. (2022) and Xiao et al., Prog. Nucl. Energy (2023, 2026): BUMS in a separate room from the fuel-handling equipment room, isolated by the seal flange; solid-angle factor ~1e-8; BGO annulus 140 x 210 mm (optional, off by default).
- S7  Becker/Xia (IAEA-INET) and US 11,551,825: ~3,000 BUMS operations/day; 15 passes; ~90 GWd/tU discharge.
- S8  GAIN 2020 X-energy slides and ML24067A310: 1,020 pebbles/day; ~6 passes; 160-168 GWd/tHM.

Anything not in S1..S8 is ASSUMED (see params.yaml and STATION_LOG.md).
