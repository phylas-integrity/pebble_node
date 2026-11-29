"""R3.5: writes results/vast_go.json and VAST_GO.md (AWAITING USER APPROVAL; nothing is launched)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
t71 = json.load(open(os.path.join(ROOT, "results", "T7.1.json")))
t21 = json.load(open(os.path.join(ROOT, "results", "T2.1.json")))

# T7.1 projections (dem/timing.md, upper = physics rule a = 2); hours of wall per 6-pass run at -j 4
proj = {"20k": [38.5, 67.0], "50k": [115.5, 418.6]}
import statistics
from tools.status import latest
OFF = json.load(open(os.path.join(ROOT, "results", "vast_offers_20261104.json")))   # vastai search offers, timestamped
MIN_RAM_MB, MIN_REL, N_CHEAP = 64 * 1000, 0.98, 10   # 64 GB (Vast reports MB), reliability floor, offers in the median
CAP_FACTOR = 1.3


def tier(key):
    ok = [o for o in OFF["queries"][key]["offers"] if (o["cpu_ram"] or 0) >= MIN_RAM_MB and (o["reliability2"] or 0) >= MIN_REL]
    ok.sort(key=lambda o: o["dph_total"])
    top = ok[:N_CHEAP]
    return {"n_eligible": len(ok), "cheapest_usd_h": round(top[0]["dph_total"], 4) if top else None,
            "median_of_cheapest_usd_h": round(statistics.median(o["dph_total"] for o in top), 4) if top else None,
            "offer_ids": [o["id"] for o in top]}


cpu_only = tier("cpu_only")
cpu = tier("cpu32_ram64")
gpu = tier("gpu_rtx4090_cpu32_ram64")
price = cpu["median_of_cheapest_usd_h"]

t21_s = t21["fit"]["runtime_s"]
t21_rows = t21["fit"]["train_rows"]
t23_rows = 50000 * 6 * t21["fit"]["k_aug"]            # 50k pebbles x 6 passes x the T2.1 augmentation factor
t23_h = t21_s * t23_rows / t21_rows / 3600            # linear in rows, laptop CPU rate (upper bound on a 32 vCPU host)

jobs = {
    "T7.2": {"what": "DEM 20k pebbles, 6 passes (dem/bed.py, -j 4)", "instance": ">= 32 cores, >= 64 GB (GPU attached, unused)", "hours": proj["20k"][1]},
    "T7.3": {"what": "DEM 50k pebbles, 6 passes; gate: 1-pass jam check first (1/6 of the hours)", "instance": ">= 32 cores, >= 64 GB (GPU attached, unused)",
             "hours": proj["50k"][1]},
    "T2.3": {"what": "posterior (T2.1 MLP design) on T7.2/T7.3 histories; runs after them", "instance": ">= 32 cores, >= 64 GB (GPU attached, unused)",
             "hours": round(t23_h, 1)},
}
jobs["T7.3"]["gpu_tier_usd_h"] = gpu["median_of_cheapest_usd_h"]
jobs["T7.3"]["gpu_tier_expected_usd"] = round(jobs["T7.3"]["hours"] * gpu["median_of_cheapest_usd_h"], 2)
for j in jobs.values():
    j["expected_usd"] = round(j["hours"] * price, 2)
    j["cap_usd"] = round(j["expected_usd"] * CAP_FACTOR, 2)
expected = round(sum(j["expected_usd"] for j in jobs.values()), 2)
total = round(sum(j["cap_usd"] for j in jobs.values()), 2)
st = latest()
out = {"task": "R3.5", "scale": "toy", "status": "AWAITING USER APPROVAL", "search_utc": OFF["search_utc"],
       "selection": {"min_ram_mb": MIN_RAM_MB, "min_reliability": MIN_REL, "n_cheapest": N_CHEAP},
       "tiers": {"cpu_only_num_gpus_0": cpu_only, "cpu32_ram64_any_gpu": cpu, "gpu_rtx4090": gpu},
       "planning_price_usd_h": price, "cap_factor": CAP_FACTOR, "t2_1_runtime_s": t21_s, "t2_1_train_rows": t21_rows,
       "t2_3_rows": t23_rows, "dem_projection_h": proj, "jobs": jobs, "expected_total_usd": expected, "total_cap_usd": total,
       "prerequisites": {"passed": [t for t in ["T1.3", "T2.1", "T4.1", "T4.2", "T5.1", "T6.1", "T7.1"] if st.get(t, "").startswith("passed")],
                         "not_passed": {"T2.2": st.get("T2.2")}},
       "t7_1_status": t71["status"],
       "constants": {"search_date": [2026, 11, 4], "offers_file_date": 20261104, "vcpu": 32, "ram_gb": 64, "gpu_model_number": 4090, "passes": 6, "dem_threads": 4,
                     "t2_2_attempts": 3, "jam_check_passes": 1}}
json.dump(out, open(os.path.join(ROOT, "results", "vast_go.json"), "w"), indent=1)

L = ["# VAST_GO (AWAITING USER APPROVAL; nothing has been launched)", "",
     "Written by the conductor for R3.5. Every number is in results/vast_go.json (tools/vast_go.py).", "",
     "## Prerequisites",
     "Passed: " + ", ".join(out["prerequisites"]["passed"]) + f". T2.2 did not pass ({st.get('T2.2')}). The brief listed T2.2 "
     "as a prerequisite; approving this file means accepting T2.3 on the T2.1 design.", "",
     "## Prices found (vastai search offers, " + OFF["search_utc"] + "; results/vast_offers_20261104.json)",
     f"- CPU-only hosts (num_gpus=0): {OFF['queries']['cpu_only']['n_offers']} offers listed, {cpu_only['n_eligible']} report "
     f">= 64 GB RAM with reliability >= {MIN_REL}: none usable for a 32 vCPU / 64 GB job.",
     f"- Hosts with >= 32 effective cores and >= 64 GB RAM (any GPU attached): {cpu['n_eligible']} eligible; cheapest "
     f"{cpu['cheapest_usd_h']} USD/h, median of the {N_CHEAP} cheapest {cpu['median_of_cheapest_usd_h']} USD/h (planning price).",
     f"- GPU tier for T7.3 (1x RTX 4090, >= 32 cores, >= 64 GB): {gpu['n_eligible']} eligible; cheapest {gpu['cheapest_usd_h']} "
     f"USD/h, median of the {N_CHEAP} cheapest {gpu['median_of_cheapest_usd_h']} USD/h. YADE is CPU-only, so the GPU tier "
     "costs more for the same DEM hours; it is listed for comparison.", "",
     "## Jobs", "| job | what | instance | hours (projection) | expected (USD) | cap, 1.3x (USD) |", "|---|---|---|---|---|---|"]
for k, j in jobs.items():
    L.append(f"| {k} | {j['what']} | {j['instance']} | {j['hours']} | {j['expected_usd']} | {j['cap_usd']} |")
L += ["", f"Expected total {expected} USD; total cost cap {total} USD ({CAP_FACTOR}x) at {price} USD/h. T7.3 on the GPU tier "
      f"would be {jobs['T7.3']['gpu_tier_expected_usd']} USD expected. Marketplace prices move; re-run the search before launch.", "",
      "## Basis and caveats",
      f"- DEM hours: T7.1 projections for 6 passes at -j 4, upper (physics) rule: 20k {proj['20k'][0]}-{proj['20k'][1]} h, "
      f"50k {proj['50k'][0]}-{proj['50k'][1]} h. These assume no jam; the measured 10k run jammed after about 1 pass "
      "(dem/timing.md), so T7.3 starts with a 1-pass jam check and stops if it jams.",
      f"- T2.3 hours: T2.1 runtime {t21_s:.1f} s for {t21_rows} rows on the laptop, scaled linearly to {t23_rows} rows. "
      "T2.3 has no spec beyond its name in the brief.",
      "- Launch only after your approval of the jobs and the cap. Stop any job at its cap."]
open(os.path.join(ROOT, "VAST_GO.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print(json.dumps({k: (j["expected_usd"], j["cap_usd"]) for k, j in jobs.items()}), expected, total, cpu, gpu)
