"""A2: measured / predicted uncollided fluence per tally -> a2_ratio.json (host side; inputs mux_audit.json, xml/fom_analog/fom_analog.json,
xml/station/smoke_flux.json, xml/spectrum/spectrum.json). Prediction = exp(-mu_x)/(4 pi r^2) from the measured-pebble centre; 'sphere' = average over
the tally sphere of the same expression (ray-traced sample points), because the OpenMC tally is a track-length flux divided by the sphere volume.
Flag: ratio < 0.5 or > 20 (user criterion); 1..5 consistent (buildup)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
L = lambda p: json.load(open(os.path.join(HERE, p)))
mx, an, sm, sp = L("mux_audit.json"), L("xml/fom_analog/fom_analog.json"), L("xml/station/smoke_flux.json"), L("xml/spectrum/spectrum.json")
FULL = 3   # energy bin 6.6e5-6.63e5 eV
out = {"flag_low": 0.5, "flag_high": 20.0, "tallies": {},
       "source_photons_total": {"smoke_1e5": sm["particles"] * sm["batches"], "analog_1e6": an["particles"] * an["batches"]}}  # OpenMC particles = per batch
for k, u in mx["uncollided_measured_pebble"].items():
    pred = u["sphere_average_per_cm2"]
    rec = {"mu_x": u["mu_x"], "r_mm": u["r_mm"], "pred_centre_per_cm2": u["centre_point_per_cm2"], "pred_sphere_per_cm2": pred,
           "pred_sphere_std_err": u["sphere_average_std_err"]}
    for tag, src in (("1e6", an), ("1e5", sm)):
        m = src[k]["fluence_per_src_cm2"]
        rec[f"obs_{tag}_per_cm2"] = m
        rec[f"ratio_{tag}"] = m / pred
    f = sp["tallies"][k]
    rec["obs_fullenergy_1e6_per_cm2"] = f["mean"][FULL]
    rec["obs_fullenergy_rel_err"] = f["rel_err"][FULL]
    rec["ratio_fullenergy_1e6"] = f["mean"][FULL] / pred
    rec["spectrum_per_cm2"] = f["mean"]
    rec["spectrum_rel_err"] = f["rel_err"]
    r = rec["ratio_1e6"]
    rec["flag"] = bool(r < out["flag_low"] or r > out["flag_high"])
    out["tallies"][k] = rec
T = out["tallies"]
out["p4_over_p1"] = {"predicted_sphere": T["P4_equipment_room"]["pred_sphere_per_cm2"] / T["P1"]["pred_sphere_per_cm2"],
                     "predicted_centre": T["P4_equipment_room"]["pred_centre_per_cm2"] / T["P1"]["pred_centre_per_cm2"],
                     "observed_1e5": T["P4_equipment_room"]["obs_1e5_per_cm2"] / T["P1"]["obs_1e5_per_cm2"],
                     "observed_1e6": T["P4_equipment_room"]["obs_1e6_per_cm2"] / T["P1"]["obs_1e6_per_cm2"],
                     "user_cited_observed": 75}
json.dump(out, open(os.path.join(HERE, "a2_ratio.json"), "w"), indent=1)
for k, r in T.items():
    print(k, f"pred {r['pred_sphere_per_cm2']:.3e} 1e6 {r['obs_1e6_per_cm2']:.3e} ratio {r['ratio_1e6']:.3g} 1e5 ratio {r['ratio_1e5']:.3g} fullE ratio {r['ratio_fullenergy_1e6']:.3g} flag {r['flag']}")
print(out["p4_over_p1"])
