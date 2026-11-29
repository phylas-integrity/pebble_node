"""A1: NIST XCOM total attenuation WITHOUT coherent scattering at 661.657 keV per element (refs/xcom/Z*.html, fetched from
physics.nist.gov/cgi-bin/Xcom/xcom3_1-t with Energies=0.661657, option 'cm2/g'), mixed by mass fraction (materials.md) -> xcom_table.json.
    python xcom_table.py
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ZS = {"H": 1, "C": 6, "N": 7, "O": 8, "Na": 11, "Mg": 12, "Al": 13, "Si": 14, "Ar": 18, "K": 19, "Ca": 20, "Mn": 25, "Fe": 26, "Ge": 32, "W": 74, "Pb": 82}
MAT = {  # mass fractions as in materials.md / openmc_station.make_materials; density g/cm3
    "graphite": ({"C": 1.0}, 1.75),
    "steel": ({"Fe": 0.985, "Mn": 0.010, "C": 0.005}, 7.85),
    "tungsten": ({"W": 1.0}, 19.3),
    "lead": ({"Pb": 1.0}, 11.35),
    "aluminium": ({"Al": 1.0}, 2.70),
    "germanium": ({"Ge": 1.0}, 5.32),
    "concrete": ({"H": .010, "O": .532, "Na": .029, "Mg": .002, "Al": .034, "Si": .337, "K": .013, "Ca": .044, "Fe": .014}, 2.30),
    "air": ({"C": .000124, "N": .755268, "O": .231781, "Ar": .012827}, 1.205e-3),
}
E_MEV = 0.661657
el = {}
for sym, z in ZS.items():
    txt = open(os.path.join(HERE, "refs", "xcom", f"Z{z}.html"), encoding="utf-8").read()
    row = [l for l in txt.splitlines() if re.match(r"\s+6\.617E-01", l)][0].split()
    v = [float(x) for x in row]
    el[sym] = {"Z": z, "coherent": v[1], "incoherent": v[2], "photoelectric": v[3], "pair_nuc": v[4], "pair_el": v[5],
               "total_with_coherent_cm2_g": v[6], "total_without_coherent_cm2_g": v[7]}
mats = {}
for m, (w, rho) in MAT.items():
    s = sum(w.values())
    mr = sum(f / s * el[e]["total_without_coherent_cm2_g"] for e, f in w.items())
    mats[m] = {"mass_fractions": w, "mass_fraction_sum": s, "density_g_cm3": rho, "mu_over_rho_cm2_g": mr, "mu_per_cm": mr * rho}
mats["void"] = {"mass_fractions": {}, "mass_fraction_sum": 0.0, "density_g_cm3": 0.0, "mu_over_rho_cm2_g": 0.0, "mu_per_cm": 0.0}
json.dump({"E_MeV": E_MEV, "E_eV": E_MEV * 1e6, "source": "NIST XCOM, https://physics.nist.gov/cgi-bin/Xcom/xcom3_1-t, column TOTAL ATTENUATION WITHOUT COHERENT SCATT.",
           "elements": el, "materials": mats}, open(os.path.join(HERE, "xcom_table.json"), "w"), indent=1)
for m, d in mats.items():
    print(m, d["mu_over_rho_cm2_g"], d["mu_per_cm"])
