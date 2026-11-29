"""Independent check of the benchmark: unscattered air kerma at 100 cm from a point source with the pebble's line spectrum,
with air attenuation (negligible) and no pebble self-attenuation, using NIST air mu_en/rho. Upper bound on the OpenMC number except for scatter from the floor."""
import json, numpy as np
t = json.load(open("mu_en_rho.json")); s = json.load(open("source_88p41_100h.json"))
E = np.array(s["E_keV"]) / 1e3; N = np.array(s["photons_per_s"])
mu = np.exp(np.interp(np.log(E), np.log(t["air"]["E_MeV"]), np.log(t["air"]["mu_en_rho"])))
K = (N * E * 1.602176634e-13 * mu * 1e3 / (4 * np.pi * 100.0 ** 2)).sum()      # Gy/s
Rh = K * 3600 / 8.77e-3
json.dump({"scale": "toy", "air_kerma_Gy_per_h_point_unattenuated": K * 3600, "exposure_R_per_h_point_unattenuated": Rh,
           "note": "point source, no self-attenuation, no floor, no air attenuation; 1 R = 8.77e-3 Gy air kerma"}, open("analytic_bench.json", "w"), indent=1)
print(K * 3600, Rh)
