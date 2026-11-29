"""ST.2 item 1: CSG ray-cast line-of-sight audit (runs in the openmc docker image; uses openmc.lib.find_cell on the exported model).
    python3 los_audit.py --xml xml/station --out los_audit
For every (source pebble centre, tally centre) segment: the sequence of (cell, material, path length mm), the mass thickness of everything
except air and the source pebble's own graphite, and the narrow-beam transmission at 661.657 keV (photon total cross section MT 502+504+515+517+522
of the ENDF/B-VIII.0 photoat library in /data/photon_lib; no buildup, no scatter).
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import openmc  # noqa: E402
import openmc.lib  # noqa: E402
import openmc.data  # noqa: E402
from openmc_station import make_materials, CS137_E  # noqa: E402

STEP_MM = 0.25
E = CS137_E


def mu_table():
    """linear attenuation coefficient mu (1/cm) and density rho (g/cm3) per material name at E."""
    libdir = "/data/photon_lib"
    xs = {}
    out = {}
    M = make_materials()
    for key, m in M.items():
        tot = 0.0
        for nuc, ad in m.get_nuclide_atom_densities().items():
            el = re.match(r"[A-Z][a-z]?", nuc).group(0)
            if el not in xs:
                f = glob.glob(os.path.join(libdir, f"{el}.h5"))
                ph = openmc.data.IncidentPhoton.from_hdf5(f[0])
                xs[el] = float(sum(ph[mt].xs(E) for mt in (502, 504, 515, 517, 522)))
            tot += ad * xs[el] * 1.0   # atom/b-cm * b = 1/cm
        out[m.name] = (tot, m.density)
    out["void"] = (0.0, 0.0)
    return out


def cell_at(x, y, z):
    try:
        cl, _ = openmc.lib.find_cell((x / 10.0, y / 10.0, z / 10.0))
        return cl
    except Exception:
        return None


def trace(p0, p1, names, mats):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    n = int(np.ceil(L / STEP_MM))
    ts = np.linspace(0, 1, n + 1)

    def lab(t):
        cl = cell_at(*(p0 + t * (p1 - p0)))
        return None if cl is None else cl.id

    ids = [lab(t) for t in ts]
    # bisect every change to 1e-3 mm
    edges = [0.0]
    for i in range(n):
        if ids[i] != ids[i + 1]:
            a, b = ts[i], ts[i + 1]
            ia = ids[i]
            for _ in range(20):
                mid = 0.5 * (a + b)
                if lab(mid) == ia:
                    a = mid
                else:
                    b = mid
            edges.append(0.5 * (a + b))
    edges.append(1.0)
    segs = []
    for a, b in zip(edges[:-1], edges[1:]):
        cid = lab(0.5 * (a + b))
        nm = names.get(cid, "lost") if cid is not None else "lost"
        mt = mats.get(cid, "void")
        d = (b - a) * L
        if segs and segs[-1][0] == nm:
            segs[-1][2] += d
        else:
            segs.append([nm, mt, d])
    return L, segs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml", default="xml/station")
    ap.add_argument("--out", default="los_audit")
    a = ap.parse_args()
    xml = os.path.abspath(a.xml)
    rep = json.load(open(os.path.join(xml, "cells_bbox.json")))
    src = {k: (0.0, 0.0, z) for k, z in rep["pebbles"].items()}
    tal = {k: tuple(v) for k, v in rep["tally_positions_mm"].items()}
    outbase = os.path.abspath(a.out)
    tab = mu_table()
    os.chdir(xml)
    openmc.lib.init(output=False)
    import xml.etree.ElementTree as ET
    mname = {m.get("id"): m.get("name") for m in ET.parse("materials.xml").getroot().iter("material")}
    names, mats = {}, {}
    for cl in ET.parse("geometry.xml").getroot().iter("cell"):
        i = int(cl.get("id"))
        names[i] = cl.get("name")
        mats[i] = mname.get(cl.get("material"), "void")
    res = {"E_eV": E, "step_mm": STEP_MM, "mu_per_cm_and_rho": {k: [float(a), float(b)] for k, (a, b) in tab.items()}, "segments": []}
    for pk, pt in tal.items():
        for sk, sp in src.items():
            L, segs = trace(sp, pt, names, mats)
            own = (sk + "_fuel", sk + "_shell")
            mass = 0.0
            mfp = 0.0
            for nm, mt, d in segs:
                mu, rho = tab.get(mt, (0.0, 0.0))
                if mt == "air" or nm in own or nm.startswith("tally_"):
                    # the source pebble's own graphite and air do not count as shielding (air counted in transmission only)
                    mfp += mu * d / 10.0
                    continue
                mass += rho * d / 10.0
                mfp += mu * d / 10.0
            T = float(np.exp(-mfp))
            res["segments"].append({"tally": pk, "source": sk, "length_mm": float(L), "pieces": [[n, m, round(d, 3)] for n, m, d in segs],
                                    "mass_thickness_g_cm2": float(mass), "transmission_661keV": T,
                                    "strict_unshielded": bool(mass < 7.85), "tvl_unshielded": bool(T >= 0.1)})
    openmc.lib.finalize()
    json.dump(res, open(outbase + ".json", "w"), indent=1)
    print("done", len(res["segments"]))


if __name__ == "__main__":
    main()
