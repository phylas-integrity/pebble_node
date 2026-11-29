"""TH.1a OpenMC driver (runs in the openmc docker image via run_openmc_th1a.sh).
  python3 run_th1a.py bench  --src source_88p41_100h.json --particles 1000000 --batches 10 --out xml_bench
  python3 run_th1a.py station --src SRC.json --ww WW.h5|none --particles N --batches B --out DIR [--threads 2]
Dose = track-length flux x EnergyFunctionFilter(E * mu_en/rho(E)) / sphere volume (Gy per source photon); fluence also scored.
Air kerma uses NIST air mu_en/rho, silicon dose uses NIST Si mu_en/rho (mu_en_rho.json)."""
import argparse, glob, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "station"))
import numpy as np
import openmc
from openmc_station import build_station, build_benchmark, c
from station_params import Params
J_PER_EV = 1.602176634e-19


def src_from_json(path, space):
    d = json.load(open(path))
    E = np.array(d["E_keV"]) * 1e3
    p = np.array(d["photons_per_s"], float)
    s = openmc.IndependentSource(space=space, energy=openmc.stats.Discrete(E, p / p.sum()), particle="photon")
    return s, d


def fuel_space(rf_cm, centre):
    sp = openmc.stats.SphericalIndependent(r=openmc.stats.PowerLaw(0.0, rf_cm, 2), cos_theta=openmc.stats.Uniform(-1, 1),
                                           phi=openmc.stats.Uniform(0, 2 * np.pi), origin=centre)
    return sp


def efilters():
    t = json.load(open(os.path.join(HERE, "mu_en_rho.json")))
    out = {}
    for m in ("air", "silicon"):
        E = np.array(t[m]["E_MeV"]) * 1e6
        f = E * J_PER_EV * np.array(t[m]["mu_en_rho"]) * 1e3        # Gy cm2 per unit fluence (kerma/dose in material m)
        # drop duplicated edge energies by nudging
        for i in range(1, len(E)):
            if E[i] <= E[i - 1]:
                E[i] = E[i - 1] * (1 + 1e-9)
        out[m] = openmc.EnergyFunctionFilter(E, f, interpolation="log-log")
    return out


def run(args):
    P = Params()
    os.makedirs(args.out, exist_ok=True)
    out = os.path.abspath(args.out)
    if args.mode == "bench":
        B, geom = build_benchmark(P)
        cells = {"bench": "tally_bench"}
        rf = c(P.v("fuel_zone_radius"))
        centres = [(0.0, 0.0, 0.0)]
    else:
        B, geom, P_pos, names, zs = build_station(P)
        cells = {k: "tally_" + k for k in P_pos}
        rf = c(P.v("fuel_zone_radius"))
    mats = openmc.Materials(sorted(set(cl.fill for cl in B.cells if cl.fill is not None), key=lambda m: m.name))
    # sources
    srcs = []
    if args.mode == "bench":
        s, d = src_from_json(args.src, fuel_space(rf, (0, 0, 0))); s.strength = 1.0; srcs = [s]
    else:
        spec = json.load(open(args.src_map))      # {"pebble_0": {"file":..., "strength": photons/s}, "q_up_1": ...}
        tot = sum(v["strength"] for v in spec.values())
        for nm, v in spec.items():
            z = dict(zip(names, zs))[nm]
            s, _ = src_from_json(v["file"], fuel_space(rf, (0, 0, c(z))))
            s.strength = v["strength"] / tot
            srcs.append(s)
    st = openmc.Settings()
    st.run_mode = "fixed source"; st.photon_transport = True
    st.particles = args.particles; st.batches = args.batches
    st.source = srcs; st.cutoff = {"energy_photon": 1.0e4}; st.seed = args.seed; st.output = {"tallies": False}
    if args.ww and args.ww != "none":
        from openmc_fom import load_ww
        st.weight_windows = load_ww(os.path.abspath(args.ww)); st.weight_windows_on = True
    tl = openmc.Tallies()
    ef = efilters()
    pf = openmc.ParticleFilter(["photon"])
    for k, cn in cells.items():
        cf = openmc.CellFilter(B.named[cn])
        t = openmc.Tally(name=f"flux_{k}"); t.filters = [cf, pf]; t.scores = ["flux"]; tl.append(t)
        for m in ("air", "silicon"):
            t = openmc.Tally(name=f"dose_{m}_{k}"); t.filters = [cf, pf, ef[m]]; t.scores = ["flux"]; tl.append(t)
    os.chdir(out)
    for f in glob.glob("statepoint.*.h5"):
        os.remove(f)
    geom.export_to_xml(); mats.export_to_xml(); st.export_to_xml(); tl.export_to_xml()
    t0 = time.time()
    openmc.run(threads=args.threads, output=True)
    wall = time.time() - t0
    sp = openmc.StatePoint(sorted(glob.glob("statepoint.*.h5"))[-1])
    rname = "tally_radius" if args.mode == "station" else "bench_tally_radius"
    vol = 4.0 / 3.0 * np.pi * c(P.v(rname)) ** 3
    res = {"mode": args.mode, "particles_per_batch": args.particles, "batches": args.batches, "histories": args.particles * args.batches,
           "wall_s": wall, "simulation_s": float(sp.runtime["simulation"]), "threads": args.threads, "ww": args.ww, "seed": args.seed,
           "params_hash": P.hash, "units": "per source photon: fluence cm-2, dose Gy", "tallies": {}}
    for k in cells:
        r = {}
        for key, nm in (("fluence_cm2", f"flux_{k}"), ("air_kerma_Gy", f"dose_air_{k}"), ("si_dose_Gy", f"dose_silicon_{k}")):
            t = sp.get_tally(name=nm)
            m, sd = float(t.mean.ravel()[0]) / vol, float(t.std_dev.ravel()[0]) / vol
            r[key] = {"mean": m, "std_dev": sd, "rel_err": (sd / m if m > 0 else None)}
        res["tallies"][k] = r
    json.dump(res, open("result_per_photon.json", "w"), indent=1)
    sp.close()
    print(json.dumps(res["tallies"], indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["bench", "station"])
    ap.add_argument("--src", default=None)
    ap.add_argument("--src-map", default=None)
    ap.add_argument("--ww", default=None)
    ap.add_argument("--particles", type=int, default=1000000)
    ap.add_argument("--batches", type=int, default=10)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    run(ap.parse_args())
