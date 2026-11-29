import json
S5 = 33.5; GY_PER_R = 8.77e-3
def rate(src, res):
    N = json.load(open(src)); r = json.load(open(res)); t = r["tallies"]["bench"]["air_kerma_Gy"]
    gyh = t["mean"] * N["photons_per_s_total"] * 3600
    return {"source_file": src, "n_lines": N["n_lines"], "n_radiating_labels": N["n_radiating_labels"], "photons_per_s_total": N["photons_per_s_total"],
            "histories": r["histories"], "simulation_s": r["simulation_s"], "air_kerma_Gy_per_h": gyh, "air_kerma_rel_err": t["rel_err"],
            "exposure_R_per_h": gyh / GY_PER_R, "ratio_to_S5": gyh / GY_PER_R / S5}
full = rate("source_88p41_100h.json", "xml_bench/result_per_photon.json")
t11 = rate("source_88p41_100h_T11only.json", "xml_bench_T11only/result_per_photon.json")
d = json.load(open("diagnose_bench.json")); a = json.load(open("analytic_bench.json"))
ok = 0.5 <= full["ratio_to_S5"] <= 2.0
out = {"scale": "toy", "variant": "ornl_benchmark", "burnup_GWd_tHM": 88.41, "cooling_h": 100.0, "S5_R_per_h": S5, "S5_source": "ORNL/SPR-2023/2988",
       "gray_per_roentgen_air_kerma": GY_PER_R, "gate_band": [0.5, 2.0], "gate_source": "full line spectrum: T1.1 inventory plus T1.3 short-lived set (all lines in measurement.gen_spectra.line_table)",
       "gate_result": full, "gate_passed": ok, "diagnostic_T11_nuclides_only_NOT_THE_GATE": t11,
       "analytic_point_unattenuated_R_per_h": a["exposure_R_per_h_point_unattenuated"], "analytic_short_lived_share_R_per_h": d["short_lived_screened_in_R_per_h"],
       "analytic_T11_only_R_per_h": d["T11_nuclides_only_R_per_h"], "analytic_top_labels_R_per_h": dict(list(d["by_label_R_per_h"].items())[:6]),
       "tally": "air sphere radius 31.3 mm (S3 crystal radius) at 100 cm, concrete floor 100 cm below, pebble alone; air kerma by NIST air mu_en/rho (EnergyFunctionFilter)",
       "stop": not ok}
json.dump(out, open("benchmark.json", "w"), indent=1); print(json.dumps({k: out[k] for k in ("gate_passed",)}), full["exposure_R_per_h"], full["ratio_to_S5"], t11["exposure_R_per_h"], t11["ratio_to_S5"], t11["n_lines"])
