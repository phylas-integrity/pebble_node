"""R3.6: FOM gains (windowed / analog) for the pre-A2 (superseded) and post-A2 windows, and the spectrum bin edges in keV,
so the numbers quoted in STATION_LOG.md trace to a JSON.  python fom_compare.py -> fom_compare.json"""
import json
import os
import re
import subprocess

import yaml

D = os.path.dirname(os.path.abspath(__file__))
ld = lambda p: json.load(open(os.path.join(D, p)))
an = ld("xml/fom_analog/fom_analog.json")
runs = {"pre_A2_superseded": ld("xml/fom_ww/fom_ww.json"), "post_A2": ld("xml/fom_ww_postA2/fom_ww.json")}
out = {"scale": "toy", "note": "FOM = 1/(rel_err^2 T); post_A2 transport ran under foreign CPU load (acc_u1q_S_struct), "
       "so its gains are not a valid figure of merit (logs/ST.2/VERIFY_2.md)", "gain": {}, "transport_s": {}}
for name, w in runs.items():
    out["transport_s"][name] = w["runtime_s"]["transport"]
    out["gain"][name] = {}
    for t, v in w.items():
        if isinstance(v, dict) and "fom_per_s" in v:
            a = an.get(t, {}).get("fom_per_s")
            g = v["fom_per_s"] / a if a and v["fom_per_s"] else None
            out["gain"][name][t] = None if g is None else (round(g, 3) if g < 1 else round(g, 2))
out["spectrum_bounds_keV"] = [e / 1e3 for e in ld("xml/spectrum/spectrum.json")["energy_bounds_eV"]]
st1 = yaml.safe_load(subprocess.run(["git", "show", "1af6382:hardware_env/station/params.yaml"], cwd=D, capture_output=True,
                                    text=True, check=True).stdout)
out["log_constants"] = {
    "st1_param_count": len(st1["params"]), "param_count_now": len(yaml.safe_load(open(os.path.join(D, "params.yaml")))["params"]),
    "smoke_test_timeout_s": int(re.search(r"--no-debug\", (\d+)\)", open(os.path.join(D, "..", "..", "tests", "test_station.py")).read()).group(1)),
    "cs137_line_keV": float(re.search(r"point ([\d.]+) keV", open(os.path.join(D, "openmc_station.py")).read()).group(1))}
json.dump(out, open(os.path.join(D, "fom_compare.json"), "w"), indent=1)
print(json.dumps(out["gain"]))
