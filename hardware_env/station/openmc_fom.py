"""ST.2 item 4: smoke rerun (analog) and weight-window FOM study. Run inside the openmc docker image (run_openmc.sh).
    python3 openmc_fom.py analog --particles 1000000 --out xml/fom_analog
    python3 openmc_fom.py magic  --particles 200000 --iters 3 --out xml/fom_magic
    python3 openmc_fom.py ww     --particles 1000000 --ww xml/fom_magic/weight_windows.h5 --out xml/fom_ww
Photon flux (track-length) in the six tally spheres per source photon; point 661.657 keV source at the measured pebble centre.
FOM = 1/(rel_err^2 * T), T = transport (simulation) time of the final run in s.
"""
import argparse
import glob
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import openmc  # noqa: E402
from openmc_station import build_station, settings, c  # noqa: E402
from station_params import Params  # noqa: E402

TALLY = ("P1", "P2", "P3", "P4_equipment_room", "P4b", "P5")
EBOUNDS = [1.0e4, 1.0e5, 4.0e5, 1.0e6]
WW_FLOOR = 1.0e-3   # lower window bounds are raised to WW_FLOOR x (largest lower bound): caps the splitting factor (see load_ww)
MAX_SPLIT = 5


def load_ww(path):
    """hdf5 -> WeightWindows list with floor and split cap. ST.2b: unclipped MAGIC windows span ~9 decades in this building (P5 behind concrete),
    which makes the particle population explode (about 1e2 x the analog track count per batch); the floor bounds the splitting."""
    ww = openmc.hdf5_to_wws(path)[-1:]   # the file written during iteration k holds the k window sets (all earlier ones + the new one); only the newest is used
    top = max(float(w.lower_ww_bounds.max()) for w in ww)
    for w in ww:
        lb = np.array(w.lower_ww_bounds, dtype=float)
        w.lower_ww_bounds = np.where(lb > 0, np.maximum(lb, WW_FLOOR * top), 0.0)
        w.max_split = MAX_SPLIT
    return ww


def make_model(P, particles, batches, seed):
    B, geom, P_pos, names, zs = build_station(P)
    mats = openmc.Materials(sorted(set(cl.fill for cl in B.cells if cl.fill is not None), key=lambda m: m.name))
    tl = openmc.Tallies()
    pf = openmc.ParticleFilter(["photon"])
    for k in TALLY:
        t = openmc.Tally(name=f"flux_{k}")
        t.filters = [openmc.CellFilter(B.named[f"tally_{k}"]), pf]
        t.scores = ["flux"]
        tl.append(t)
    st = settings(particles, batches, seed=seed)
    return B, geom, mats, st, tl


def room_mesh(P, dx_mm):
    v = P.v
    x0, x1 = v("eq_x_outer"), v("bums_x_outer")
    y0, y1 = -v("building_half_y"), v("building_half_y")
    z0, z1 = v("floor_bottom_z"), v("roof_top_z")
    m = openmc.RegularMesh(name="ww_room")
    m.dimension = tuple(int(round((b - a) / dx_mm)) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
    m.lower_left = (c(x0), c(y0), c(z0))
    m.upper_right = (c(x1), c(y1), c(z1))
    return m


def report(P, sp, extra):
    vol = 4.0 / 3.0 * np.pi * c(P.v("tally_radius")) ** 3
    out = {"particles": int(sp.n_particles), "batches": int(sp.n_batches), "runtime_s": {k: float(x) for k, x in sp.runtime.items()},
           "units": "photons per cm2 per source photon (track-length flux / sphere volume); rel_err from batch statistics", **extra}
    T = float(sp.runtime["simulation"])
    for k in TALLY:
        t = sp.get_tally(name=f"flux_{k}")
        m, sd = float(t.mean.ravel()[0]) / vol, float(t.std_dev.ravel()[0]) / vol
        re_ = sd / m if m > 0 else None
        out[k] = {"fluence_per_src_cm2": m, "std_dev": sd, "rel_err": re_, "fom_per_s": (1.0 / (re_ ** 2 * T) if re_ else None)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["analog", "magic", "ww"])
    ap.add_argument("--particles", type=int, default=1000000)
    ap.add_argument("--batches", type=int, default=20)
    ap.add_argument("--iters", type=int, default=3)
    ap.add_argument("--mesh-mm", type=float, default=200.0)
    ap.add_argument("--ww", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--init-ww", default=None, help="magic: start from this window file (iteration 1 result) and run iterations start-iter..iters")
    ap.add_argument("--start-iter", type=int, default=1)
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args()
    P = Params()
    ww_in = os.path.abspath(a.ww) if a.ww else None
    init_in = os.path.abspath(a.init_ww) if a.init_ww else None
    os.makedirs(a.out, exist_ok=True)
    os.chdir(a.out)
    for f in glob.glob("statepoint.*.h5"):
        os.remove(f)
    if a.mode in ("analog", "ww"):
        B, geom, mats, st, tl = make_model(P, a.particles, a.batches, seed=11)
        if a.mode == "ww":
            st.weight_windows = load_ww(ww_in)
            st.weight_windows_on = True

        t0 = time.time()

        geom.export_to_xml(); mats.export_to_xml(); st.export_to_xml(); tl.export_to_xml()
        openmc.run(threads=a.threads, output=True)
        wall = time.time() - t0
        sp = openmc.StatePoint(sorted(glob.glob("statepoint.*.h5"))[-1])
        rep = report(P, sp, {"mode": a.mode, "wall_s": wall, "ww_file": a.ww, "params_hash": P.hash})
        json.dump(rep, open(f"fom_{a.mode}.json", "w"), indent=1)
        print(json.dumps(rep, indent=1))
    else:
        mesh = room_mesh(P, a.mesh_mm)
        ww = load_ww(init_in) if init_in else None
        t_all = time.time()
        log = []
        for it in range(a.start_iter, a.iters + 1):
            B, geom, mats, st, tl = make_model(P, a.particles, 10, seed=100 + it)
            gen = openmc.WeightWindowGenerator(mesh, energy_bounds=EBOUNDS, particle_type="photon", method="magic",
                                               max_realizations=10, update_interval=10, on_the_fly=True)
            # ST.2b diagnosis: update_interval=1 applied the noisy batch-1 windows in batch 2 and the splitting exploded (secondary tracks per
            # generation 153 -> 10021 -> 3.3e6, run never finished; same with threshold 0.3). Now: windows are updated only after the last batch of an
            # iteration (update_interval = batches) and applied in the next iteration; bins with rel. err > 0.3 get no window; max_split 5; lower bounds floored (load_ww).
            gen.update_parameters = {"value": "mean", "threshold": 0.3, "ratio": 5.0}
            st.weight_window_generators = [gen]
            if ww is not None:
                st.weight_windows = ww
                st.weight_windows_on = True
            for f in glob.glob("statepoint.*.h5"):
                os.remove(f)
            geom.export_to_xml(); mats.export_to_xml(); st.export_to_xml(); tl.export_to_xml()
            t0 = time.time()
            openmc.run(threads=a.threads, output=True)
            dt = time.time() - t0
            os.replace("weight_windows.h5", f"weight_windows_it{it}.h5")
            ww = load_ww(f"weight_windows_it{it}.h5")
            sp = openmc.StatePoint(sorted(glob.glob("statepoint.*.h5"))[-1])
            log.append({"iter": it, "wall_s": dt, "particles": a.particles, "with_ww": it > 1,
                        "ww_nonzero_lower_bounds": int(sum(int((w.lower_ww_bounds > 0).sum()) for w in ww)),
                        "ww_total_bins": int(sum(w.lower_ww_bounds.size for w in ww))})
            sp.close()   # StatePoint keeps summary.h5 open; the next iteration's openmc then aborts ("Failed to open HDF5 file with mode 'w': summary.h5")
            print(log[-1], flush=True)
        os.replace(f"weight_windows_it{a.iters}.h5", "weight_windows.h5")
        json.dump({"generation": log, "generation_wall_s": time.time() - t_all, "mesh_dim": list(mesh.dimension),
                   "mesh_mm": a.mesh_mm, "energy_bounds_eV": EBOUNDS, "params_hash": P.hash}, open("magic_log.json", "w"), indent=1)


if __name__ == "__main__":
    main()
