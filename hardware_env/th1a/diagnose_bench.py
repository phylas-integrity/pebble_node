"""Attribution of the benchmark overshoot by radiating nuclide (analytic unscattered air kerma shares, same formula as analytic_bench.py); nothing is tuned."""
import json, numpy as np, sys, os
sys.path.insert(0, os.path.abspath("../.."))
from measurement import gen_spectra as G, short_lived as SL
t = json.load(open("mu_en_rho.json")); s = json.load(open("source_88p41_100h.json"))
E, I, K, lab = G.line_table(); E = np.array(E) / 1e3
N = np.array(s["photons_per_s"])
mu = np.exp(np.interp(np.log(E), np.log(t["air"]["E_MeV"]), np.log(t["air"]["mu_en_rho"])))
k = N * E * 1.602176634e-13 * mu * 1e3 / (4 * np.pi * 1e4) * 3600 / 8.77e-3   # R/h per line, point unattenuated
by = {}
for l, x in zip(lab, k):
    by[l] = by.get(l, 0) + x
tot = sum(by.values())
sim_over_pt = json.load(open("benchmark_raw.json"))["sim_over_point"] if os.path.exists("benchmark_raw.json") else None
t11 = {"Ba137m", "Cs134", "Eu154", "Ce144", "Pr144", "Zr95", "Nb95", "Nb95m", "Ru106", "Rh106"}
res = {"scale": "toy", "R_per_h_point_unattenuated_total": tot,
       "by_label_R_per_h": dict(sorted(by.items(), key=lambda x: -x[1])),
       "T11_nuclides_only_R_per_h": sum(v for l, v in by.items() if l in t11),
       "short_lived_screened_in_R_per_h": sum(v for l, v in by.items() if l not in t11),
       "note": "attribution only; S5 = 33.5 R/h; nothing tuned"}
json.dump(res, open("diagnose_bench.json", "w"), indent=1)
print(tot, res["T11_nuclides_only_R_per_h"], res["short_lived_screened_in_R_per_h"]); print(list(res["by_label_R_per_h"].items())[:8])
