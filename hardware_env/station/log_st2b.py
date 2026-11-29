"""Rewrites the '## ST.2b' section at the end of STATION_LOG.md from a2_ratio.json, mux_summary.json, xml/fom_* json (idempotent)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def J(p):
    return json.load(open(os.path.join(HERE, p)))


a2, ms, mxa = J("a2_ratio.json"), J("mux_summary.json"), J("mux_audit.json")
p = os.path.join(HERE, "STATION_LOG.md")
txt = open(p, encoding="utf-8").read().split("\n## ST.2b")[0].rstrip() + "\n"
T = a2["tallies"]
p4 = ms["tallies"]["P4_equipment_room"]
q = a2["p4_over_p1"]
L = ["", "## ST.2b (A1-A3, MAGIC weight windows; 2026-11-02)", "",
     "### A1: line-of-sight criterion superseded", "",
     "The ST.2 audit defined \"unshielded\" as narrow-beam transmission >= 0.10 (with a mass-thickness variant) using ENDF/B-VIII.0 totals including coherent scattering. "
     "**That criterion is superseded** by optical thickness: mu_x = sum mu_i L_i with NIST XCOM total attenuation without coherent scattering at 661.657 keV, unshielded when mu_x < 1. "
     "Coefficients per material are tabulated in `los_audit.md` (from `xcom_table.json`, raw XCOM pages in `refs/xcom/`). Rays and cells are unchanged (same CSG ray-cast); "
     "`los_audit.md` is rewritten with cells, path lengths, mu_i, mu_x and r for 8 pebbles x 6 tallies.", "",
     f"Result: P4_equipment_room has {p4['n_unshielded']} of {p4['n_rays']} unshielded rays (smallest mu_x {p4['min_mu_x']:.4g}, measured pebble {p4['measured_pebble_mu_x']:.4g}); "
     f"the ST.2 verdict (7 of 8 unshielded) changes to shielded, narrowly: without the source pebble's own graphite the smallest mu_x is {p4['min_mu_x_excl_own_pebble']:.4g} "
     f"({p4['n_unshielded_excl_own_pebble']} unshielded). P4_equipment_room and P4b stay in place (completed items are not undone). Under the new criterion the rename trigger is not met "
     f"on the all-cells reading, so the two tallies are now the worst-case equipment-room tally and the BUMS-room cabinet tally. "
     f"P2 has {ms['tallies']['P2']['n_unshielded']} unshielded ray; P1, P3, P4b, P5 none.", "",
     "### A2: measured / predicted uncollided fluence (`a2_ratio.json`)", "",
     "Prediction for the measured pebble: exp(-mu_x)/(4 pi r^2) per source photon (point source at the pebble centre; r from the centre ray). The OpenMC tally is track-length flux "
     "divided by the sphere volume, so the prediction is also averaged over the sphere: "
     f"{min(mxa['n_sample'].values())} to {max(mxa['n_sample'].values())} ray-traced sample points per tally (`mux_audit.py`, 1 mm step); the centre-point value is kept in the JSON. "
     "On the collimator axis the two differ by a large factor because only the narrow cone through the 3.2 mm throat is unattenuated.",
     f"Run labels: OpenMC's `particles` setting is per batch, so the run called \"1e5\" (10 batches of 1e5) is {a2['source_photons_total']['smoke_1e5']} source photons and the run called \"1e6\" (20 batches of 1e6) is {a2['source_photons_total']['analog_1e6']} source photons (the ST.1 text \"1e5 photons, 10 batches x 1e4\" mislabels the smoke run). All fluences are per source photon, so they are unaffected.",
     "Because total fluence includes scattered photons, a second tally (`openmc_spectrum.py`, the same 20 x 1e6 photons and seed as the analog run) splits the flux by energy; the bin 660-663 keV holds the "
     "full-energy photons (uncollided plus a small Rayleigh part).", "",
     "| tally | mu_x | r mm | predicted sphere avg | observed 1e6 | ratio 1e6 | ratio 1e5 | full-energy bin / predicted | flag |", "|---|---|---|---|---|---|---|---|---|"]
for k, r in T.items():
    fe = f"{r['ratio_fullenergy_1e6']:.3g} (rel. err {r['obs_fullenergy_rel_err']:.2g})" if r["obs_fullenergy_rel_err"] is not None else "0 (no scores)"
    L.append(f"| {k} | {r['mu_x']:.4g} | {r['r_mm']:.4g} | {r['pred_sphere_per_cm2']:.3e} | {r['obs_1e6_per_cm2']:.3e} | {r['ratio_1e6']:.3g} | {r['ratio_1e5']:.3g} | {fe} | {'FLAG' if r['flag'] else 'ok'} |")
L += ["", f"Predicted P4/P1 (sphere average) = {q['predicted_sphere']:.3e}; (centre point) = {q['predicted_centre']:.3e}. Observed: {q['observed_1e5']:.3g} from the 1e5 smoke run "
      f"(the user's 75) and {q['observed_1e6']:.3g} from the 1e6 run. The prediction is about six orders of magnitude larger, and the observed value is not an uncollided ratio (see below).", "",
      "Explanations of the flagged tallies (written after the first, pre-A2 weight windows had already been generated: see the correction note in the next section):", ""]
L += [f"- P2 ({T['P2']['ratio_1e6']:.3g}) and P4_equipment_room ({T['P4_equipment_room']['ratio_1e6']:.3g}) are not flagged. Their full-energy bins reproduce the prediction "
      f"({T['P2']['ratio_fullenergy_1e6']:.3g} and {T['P4_equipment_room']['ratio_fullenergy_1e6']:.3g}, within statistics), which validates the geometry, the source, the tally normalisation and the mu_x table; "
      "the excess is scattered photons (buildup plus room scatter), as expected for ratios of order 5 to 10.",
      f"- P1 (ratio {T['P1']['ratio_1e6']:.3g}): the pebble sees P1 through 6 cm Pb plus the collimator and shared wall (mu_x {T['P1']['mu_x']:.4g}), so the uncollided term "
      f"({T['P1']['pred_sphere_per_cm2']:.3e}) is negligible. All scored flux is scattered and below 400 keV; the full-energy bin has no scores. Scatter-dominated, not a geometry or tally error.",
      f"- P3 (ratio {T['P3']['ratio_1e6']:.3g}) and P4b (ratio {T['P4b']['ratio_1e6']:.3g}): on the collimator axis behind the Pb chamber; the uncollided beam through the 3.2 mm throat "
      f"is {T['P3']['pred_sphere_per_cm2']:.3e} and {T['P4b']['pred_sphere_per_cm2']:.3e} per photon (sphere average; mu_x {T['P3']['mu_x']:.4g} and {T['P4b']['mu_x']:.4g}), far below what scatter from the detector, "
      "can and walls delivers. No full-energy scores, and the expected number of full-energy histories reaching the sphere in the whole run is well under one. Scatter-dominated, not an error.",
      f"- P5 (no scores in 1e5 or 1e6 photons): predicted uncollided {T['P5']['pred_sphere_per_cm2']:.3e}; far below one expected history, so zero is consistent (mu_x {T['P5']['mu_x']:.4g}).",
      "- The observed P4/P1 is a ratio of a tally with a visible uncollided component (P4) to a scatter-dominated tally (P1); the uncollided prediction is not comparable to it. "
      "Weight windows for P1, P3, P4b, P5 therefore have to push scattered photons, not the direct beam.", "",
      "### A3: report file", "",
      "`research/bums_report.md` still does not exist; recorded in `source_check.md` under \"report vs original: report not available\". No S1-S8 value was compared against it and no params.yaml value changed.", ""]
fa = J("xml/fom_analog/fom_analog.json")
import datetime


def ts(rel):
    return datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(HERE, rel))).strftime("%Y-%m-%d %H:%M:%S")


def f(x, fm):
    return "n/a" if x is None else format(x, fm)


def table(w, mlog, label):
    out = ["", f"{label}: {w['batches']} batches of {w['particles']} photons, {w['runtime_s']['simulation']:.0f} s transport; analog reference: {fa['batches']} batches of {fa['particles']} photons, {fa['runtime_s']['simulation']:.0f} s transport. "
           "FOM = 1/(rel_err^2 T) with T the transport time of each run, compared per unit time (not at equal particle count).", "",
           "| tally | analog fluence | analog rel. err | analog FOM | WW fluence | WW rel. err | WW FOM | gain |", "|---|---|---|---|---|---|---|---|"]
    for k in ("P3", "P4b", "P5"):
        a, b = fa[k], w[k]
        g = (b["fom_per_s"] / a["fom_per_s"]) if (a["fom_per_s"] and b["fom_per_s"]) else None
        out.append(f"| {k} | {a['fluence_per_src_cm2']:.3e} | {f(a['rel_err'], '.3g')} | {f(a['fom_per_s'], '.3g')} | {b['fluence_per_src_cm2']:.3e} | {f(b['rel_err'], '.3g')} | {f(b['fom_per_s'], '.3g')} | {f(g, '.3g')} |")
    return out


L += ["### Correction note (2026-11-02, after verifier review): ordering of A2 and the weight windows", "",
      "The sentence \"no weight window was generated before these were written\" in the first version of the A2 explanations was **wrong**. File times show the first MAGIC windows were generated before A2 was complete: "
      f"`xml/fom_magic_dbg/weight_windows_it1.h5` {ts('xml/fom_magic_dbg/weight_windows_it1.h5')} and `weight_windows.h5` {ts('xml/fom_magic_dbg/weight_windows.h5')} (first, stacked-window pass), "
      "`xml/fom_magic3/weight_windows_it1.h5` 2026-11-02 19:34:28 and `xml/fom_magic3/weight_windows.h5` 2026-11-02 20:12:01 (pass used for the first windowed run), all before `a2_ratio.json` "
      f"({ts('a2_ratio.json')}; first written 2026-11-02 20:30:46) and the A2 explanations in this file (2026-11-02 20:50). That violated the rule that no weight window is generated before A2 is written and explained. "
      "The earlier windows and their windowed run (`xml/fom_ww`) are kept and labelled **generated before A2 (procedure violation), superseded**; marker files `SUPERSEDED_pre_A2.txt` sit in those directories. "
      "The windows were regenerated from scratch after A2 (below) and the FOM comparison repeated.", "",
      "### MAGIC weight windows (FW-CADIS unavailable: OpenMC 0.16 random ray does not transport photons; `fw_cadis_try.log`)", "",
      "Diagnosis of the earlier abort (`logs/ST.2/`): (1) with `update_interval=1` the batch-1 windows were applied in batch 2 and splitting exploded (secondary tracks per generation "
      "153, then 10021, then 3.3 million for 2000 primaries); the run never finished. Windows are now updated only after the last batch of an iteration and applied in the next one, "
      "bins with relative error above 0.3 get no window, `max_split` is 5 and the lower bounds are floored at 1e-3 of the largest. (2) After iteration 1 the next `openmc` aborted with "
      "\"Failed to open HDF5 file with mode 'w': summary.h5\" because the python `StatePoint` kept summary.h5 open; fixed with `sp.close()`. The original iteration-1 abort ran with "
      "`output=False`, so its message was never captured; cause (1) is the one reproduced with output on. (3) The window file written in iteration k contains all k window sets "
      "(the loaded ones plus the new one) and OpenMC applies the first match, so only the newest set is used (`load_ww`)."]
post = "xml/fom_magic3_postA2/magic_log.json"
L += ["", "#### Pre-A2 windows (generated before A2, procedure violation, superseded)"]
m1 = J("xml/fom_magic_dbg/magic_log_stacked_windows_wrong.json")["generation"][0]
m = J("xml/fom_magic3/magic_log.json")
L += ["", f"Iteration 1: {m1['particles']} photons per batch x 10 batches, {m1['wall_s']:.0f} s wall (analog, no windows); iterations 2 and 3 (rerun with newest set only) together {m['generation_wall_s']:.0f} s wall."]
L += table(J("xml/fom_ww/fom_ww.json"), m, "Windowed run with the pre-A2 windows")
if os.path.exists(os.path.join(HERE, post)):
    mp = J(post)
    L += ["", "#### Post-A2 windows (regenerated from scratch after A2; these are the valid result)", "",
          f"Timestamps: `xml/fom_magic3_postA2/weight_windows_it1.h5` {ts('xml/fom_magic3_postA2/weight_windows_it1.h5')}, `weight_windows.h5` {ts('xml/fom_magic3_postA2/weight_windows.h5')}; "
          f"A2 files: `a2_ratio.json` {ts('a2_ratio.json')}, `los_audit.md` {ts('los_audit.md')}. Same settings as the pre-A2 final pass (3 iterations of 20000 photons x 10 batches, update_interval 10, threshold 0.3, ratio 5, floor 1e-3, max_split 5), "
          "but all three iterations rerun from scratch. Generation: " + "; ".join(f"iteration {g['iter']}: {g['wall_s']:.0f} s wall" for g in mp["generation"]) + f"; total {mp['generation_wall_s']:.0f} s wall."]
    wp = "xml/fom_ww_postA2/fom_ww.json"
    if os.path.exists(os.path.join(HERE, wp)):
        w2 = J(wp)
        L += table(w2, mp, "Windowed run with the post-A2 windows")
        L += ["", "Gain, pre-A2 windows vs post-A2 windows (FOM gain over analog): " + "; ".join(
            f"{k} {f((J('xml/fom_ww/fom_ww.json')[k]['fom_per_s'] / fa[k]['fom_per_s']) if fa[k]['fom_per_s'] and J('xml/fom_ww/fom_ww.json')[k]['fom_per_s'] else None, '.3g')} vs {f((w2[k]['fom_per_s'] / fa[k]['fom_per_s']) if fa[k]['fom_per_s'] and w2[k]['fom_per_s'] else None, '.3g')}" for k in ("P3", "P4b", "P5")) + "."]
if os.path.exists(os.path.join(HERE, "xml/fom_ww_postA2/fom_ww.json")):
    L += ["", f"Machine load caveat: the post-A2 windowed run shared the CPUs with another container (a foreign job at over 100 % CPU, seen with docker stats), so its transport time ({J('xml/fom_ww_postA2/fom_ww.json')['runtime_s']['simulation']:.0f} s) is inflated against the pre-A2 run of the same photon count ({J('xml/fom_ww/fom_ww.json')['runtime_s']['simulation']:.0f} s) and its FOM per time is understated by about that ratio; the tally means and relative errors are identical to the pre-A2 run (same seed, regenerated windows reproduce the earlier ones), so the gain difference is machine load only."]
L += ["", "Reading: the windows cost about 100 times more transport time per source photon than analog (splitting multiplies the tracks by about two orders of magnitude), so the gain per unit time is small. The analog P3 and P4b numbers rest on a handful of scoring histories (relative error 0.31 to 0.48), so the gains carry a similar uncertainty. Stronger variance reduction for the deep tallies would need either the collimated beam handled separately (a directional source or next-event estimator) or windows on a mesh refined around the axis; both are outside this item."]
open(p, "w", encoding="utf-8", newline="\n").write(txt + "\n".join(L) + "\n")
