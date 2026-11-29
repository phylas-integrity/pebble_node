"""A1/A2: optical-thickness line-of-sight audit (runs in the openmc docker image; CSG ray-cast through the exported model).
    python3 mux_audit.py --xml xml/station --out mux_audit
mu_x = sum_i mu_i L_i, mu_i = NIST XCOM total attenuation without coherent scattering at 661.657 keV (xcom_table.json) x density, summed over every
cell crossed (all pebble graphite and air included). UNSHIELDED means mu_x < 1. Also: for the measured pebble, the uncollided fluence per source
photon exp(-mu_x)/(4 pi r^2) at the tally centre and its volume average over the tally sphere (N_SAMPLE ray-traced points, 1 mm step; the tally is a
track-length flux averaged over the sphere volume).
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import openmc.lib  # noqa: E402
import los_audit as LA  # noqa: E402

N_SAMPLE = {"P1": 200, "P2": 200, "P4_equipment_room": 200, "P3": 1500, "P4b": 1500, "P5": 1500}  # on-axis tallies see the narrow collimated cone: many points
SEED = 20261102


def ball_points(n, R, rng):
    p = rng.normal(size=(n, 3)); p /= np.linalg.norm(p, axis=1)[:, None]
    return p * (R * rng.random(n) ** (1 / 3))[:, None]


def mux_of(segs, mu):
    return float(sum(mu[m] * d / 10.0 for _, m, d in segs))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--xml", default="xml/station"); ap.add_argument("--out", default="mux_audit")
    a = ap.parse_args()
    xml = os.path.abspath(a.xml); out = os.path.abspath(a.out)
    xc = json.load(open(os.path.join(HERE, "xcom_table.json")))
    mu = {k: v["mu_per_cm"] for k, v in xc["materials"].items()}
    rep = json.load(open(os.path.join(xml, "cells_bbox.json")))
    src = {k: (0.0, 0.0, z) for k, z in rep["pebbles"].items()}
    tal = {k: tuple(v) for k, v in rep["tally_positions_mm"].items()}
    Rt = float(rep.get("tally_radius_mm", 50.0))
    import yaml
    Rt = float(yaml.safe_load(open(os.path.join(HERE, "params.yaml")))["params"]["tally_radius"]["value"])
    os.chdir(xml)
    openmc.lib.init(output=False)
    import xml.etree.ElementTree as ET
    mname = {m.get("id"): m.get("name") for m in ET.parse("materials.xml").getroot().iter("material")}
    names, mats = {}, {}
    for cl in ET.parse("geometry.xml").getroot().iter("cell"):
        i = int(cl.get("id")); names[i] = cl.get("name"); mats[i] = mname.get(cl.get("material"), "void")
    res = {"E_eV": xc["E_eV"], "criterion": "unshielded if mu_x < 1", "mu_per_cm": mu, "step_mm": LA.STEP_MM, "rays": [],
           "uncollided_measured_pebble": {}, "n_sample": N_SAMPLE, "sample_step_mm": 1.0, "tally_radius_mm": Rt}
    for tk, tp in tal.items():
        for sk, sp in src.items():
            L, segs = LA.trace(sp, tp, names, mats)
            mx = mux_of(segs, mu)
            res["rays"].append({"tally": tk, "source": sk, "r_mm": float(L), "mu_x": mx, "unshielded": bool(mx < 1.0),
                                "pieces": [[n, m, round(d, 3), round(mu[m], 6)] for n, m, d in segs]})
    rng = np.random.default_rng(SEED)
    LA.STEP_MM = 1.0
    for tk, tp in tal.items():
        r0 = next(x for x in res["rays"] if x["tally"] == tk and x["source"] == "pebble_0")
        r_cm = r0["r_mm"] / 10.0
        centre = float(np.exp(-r0["mu_x"]) / (4 * np.pi * r_cm ** 2))
        vals = []
        for off in ball_points(N_SAMPLE[tk], Rt, rng):
            q = np.array(tp) + off
            Lq, sg = LA.trace((0.0, 0.0, 0.0), tuple(q), names, mats)
            vals.append(float(np.exp(-mux_of(sg, mu)) / (4 * np.pi * (Lq / 10.0) ** 2)))
        vals = np.array(vals)
        res["uncollided_measured_pebble"][tk] = {"r_mm": r0["r_mm"], "mu_x": r0["mu_x"], "centre_point_per_cm2": centre,
                                                  "sphere_average_per_cm2": float(vals.mean()), "sphere_average_std_err": float(vals.std(ddof=1) / np.sqrt(len(vals)))}
    openmc.lib.finalize()
    json.dump(res, open(out + ".json", "w"), indent=1)
    print("done", len(res["rays"]))


if __name__ == "__main__":
    main()
