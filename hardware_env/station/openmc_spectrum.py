"""A2 check: photon flux per tally sphere in energy bins, analog, to separate the full-energy part (uncollided + Rayleigh) from scattered photons.
    python3 openmc_spectrum.py --particles 1000000 --out xml/spectrum
Bins (eV): 1e4-1e5, 1e5-4e5, 4e5-6.6e5, 6.6e5-6.63e5 (full energy: source line 661657 eV), above. Same model, seed and source as openmc_fom.py analog.
"""
import argparse, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import openmc  # noqa: E402
from openmc_fom import make_model, TALLY  # noqa: E402
from station_params import Params  # noqa: E402

EB = [1.0e4, 1.0e5, 4.0e5, 6.6e5, 6.63e5, 1.0e6]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--particles", type=int, default=1000000); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    P = Params()
    os.makedirs(a.out, exist_ok=True); os.chdir(a.out)
    for f in glob.glob("statepoint.*.h5"):
        os.remove(f)
    B, geom, mats, st, tl = make_model(P, a.particles, 20, seed=11)
    tl = openmc.Tallies()
    ef = openmc.EnergyFilter(EB); pf = openmc.ParticleFilter(["photon"])
    for k in TALLY:
        t = openmc.Tally(name=f"spec_{k}"); t.filters = [openmc.CellFilter(B.named[f"tally_{k}"]), pf, ef]; t.scores = ["flux"]; tl.append(t)
    geom.export_to_xml(); mats.export_to_xml(); st.export_to_xml(); tl.export_to_xml()
    openmc.run(threads=2, output=True)
    sp = openmc.StatePoint(sorted(glob.glob("statepoint.*.h5"))[-1])
    vol = 4.0 / 3.0 * np.pi * (P.v("tally_radius") / 10.0) ** 3
    out = {"particles": a.particles, "energy_bounds_eV": EB, "units": "per cm2 per source photon", "tallies": {}}
    for k in TALLY:
        t = sp.get_tally(name=f"spec_{k}")
        out["tallies"][k] = {"mean": (t.mean.ravel() / vol).tolist(), "rel_err": [(float(s / m) if m > 0 else None) for m, s in zip(t.mean.ravel(), t.std_dev.ravel())]}
    json.dump(out, open("spectrum.json", "w"), indent=1)
    print("done")


if __name__ == "__main__":
    main()
