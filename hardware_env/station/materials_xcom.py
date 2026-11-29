"""Writes the '## NIST XCOM attenuation' section of materials.md from xcom_table.json (idempotent). Run after xcom_table.py."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
xc = json.load(open(os.path.join(HERE, "xcom_table.json")))
p = os.path.join(HERE, "materials.md")
txt = open(p, encoding="utf-8").read().split("\n## NIST XCOM attenuation")[0].rstrip() + "\n"
L = ["", "## NIST XCOM attenuation at 661.657 keV (basis of the mu_x line-of-sight audit)", "",
     "Source: NIST XCOM, Photon Cross Sections Database (M. J. Berger et al., https://physics.nist.gov/PhysRefData/Xcom/html/xcom1.html). "
     "Query: Element option, one query per element via https://physics.nist.gov/cgi-bin/Xcom/xcom3_1-t with additional energy 0.661657 MeV, "
     "output \"all quantities in cm2/g\", fetched 2026-11-02; the raw pages are saved in `refs/xcom/Z<Z>.html` and parsed by `xcom_table.py` into `xcom_table.json`. "
     "The column used is TOTAL ATTENUATION WITHOUT COHERENT SCATT. (the with-coherent column is listed for reference). Mixtures: mu/rho = sum of mass fraction x element mu/rho "
     "(mass fractions as in the table above; the concrete fractions sum to %g and are normalised); mu_i = mu/rho x density." % xc["materials"]["concrete"]["mass_fraction_sum"], "",
     "Per element:", "", "| element | Z | total without coherent (cm2/g) | total with coherent (cm2/g) |", "|---|---|---|---|"]
for e, v in xc["elements"].items():
    L.append(f"| {e} | {v['Z']} | {v['total_without_coherent_cm2_g']:g} | {v['total_with_coherent_cm2_g']:g} |")
L += ["", "Per material (the mu_i used in `los_audit.md`; `tests/test_station.py::test_f` reads this table):", "",
      "| material | mu/rho without coherent (cm2/g) | density (g/cm3) | mu_i (1/cm) |", "|---|---|---|---|"]
for m, v in xc["materials"].items():
    L.append(f"| {m} | {v['mu_over_rho_cm2_g']:.5g} | {v['density_g_cm3']:g} | {v['mu_per_cm']:.5g} |")
open(p, "w", encoding="utf-8", newline="\n").write(txt + "\n".join(L) + "\n")
