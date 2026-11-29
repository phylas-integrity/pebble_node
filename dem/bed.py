# -*- coding: utf-8 -*-
"""YADE recirculating pebble bed (run inside the pebble-yade container).

    yade -j 4 -x sim/bed.py                      # defaults below
    yade-batch -j 4 sim/params.txt sim/bed.py    # sweep (one line per run)

Geometry (m): cylinder R = 0.25 above a cone (half-angle CONE_DEG from vertical) that ends in a
chute of radius 0.06 at z = 0. Spheres r = 0.015 +-2 % uniform, FrictMat young 1e7, density 1750,
frictionAngle atan(mu), Cundall-Strack, dt = 0.8 PWaveTimeStep.

Protocol: loose cloud above the cone with the orifice plugged -> settle until mean kinetic energy
per pebble < KE_SETTLE -> remove plug (t_open) -> recirculate: every pebble with z < CHUTE_Z is
moved to a random non-overlapping spot in a thin layer above the free surface with zero velocity
(the YADE body is reused, so the persistent pebble id is stable), its pass is closed and a new one
opened. Per pass: entry_t, exit_t, mean_r (radial position averaged over samples every 0.05 s of
sim time), mean_z_rate (mean vertical velocity over the same samples).

Stopping rules (first that fires is logged): 'all_passes' (every pebble completed >= PASSES),
'sim_cap' (t - t_open >= TCAP), 'wall_cap' (wall time >= WALL_CAP_S), 'jammed' (no exit for
JAM_S of sim time).
"""
import json
import math
import os
import random
import socket
import time

import numpy as np
import yade.config

from yade import O, geom, pack, utils
from yade import (ForceResetter, InsertionSortCollider, Bo1_Sphere_Aabb, Bo1_Facet_Aabb,
                  InteractionLoop, Ig2_Sphere_Sphere_ScGeom, Ig2_Facet_Sphere_ScGeom,
                  Ip2_FrictMat_FrictMat_FrictPhys, Law2_ScGeom_FrictPhys_CundallStrack,
                  NewtonIntegrator, PyRunner, FrictMat)

utils.readParamsFromTable(mu=0.4, seed=1, N=2000, PASSES=4, TCAP=400.0, WALL_CAP_S=2700.0,
                          SNAP=0, SNAP_TMAX=40.0, OUTDIR="runs", R_CHUTE=0.06, noTableOk=True)
from yade.params.table import mu, seed, N, PASSES, TCAP, WALL_CAP_S, SNAP, SNAP_TMAX, OUTDIR, R_CHUTE  # noqa: E402

# environment overrides for single runs outside yade-batch (smoke test): BED_N=2000 BED_PASSES=1 ...
_env = {k[4:]: v for k, v in os.environ.items() if k.startswith("BED_")}
mu = float(_env.get("MU", mu)); seed = int(_env.get("SEED", seed)); N = int(_env.get("N", N))
PASSES = int(_env.get("PASSES", PASSES)); TCAP = float(_env.get("TCAP", TCAP))
WALL_CAP_S = float(_env.get("WALL_CAP_S", WALL_CAP_S)); SNAP = int(_env.get("SNAP", SNAP))
OUTDIR = _env.get("OUTDIR", OUTDIR)
R_CHUTE = float(_env.get("R_CHUTE", R_CHUTE))
# T7.1 additions (copy of pebble_twin/yade_demo/sim/bed.py): REINSERT = 'uniform' (original: random spot over the
# whole free surface) or 'central' (HTR-PM: pebbles drop into the core from ONE central fuel-loading tube,
# radius R_LOAD, POWER magazine 'A Closer Look at Two Operational SMR Designs'). TAG adds a suffix to file names.
REINSERT = _env.get("REINSERT", "uniform")
R_LOAD = float(_env.get("R_LOAD", 0.06))
TAGX = _env.get("TAGX", "")
N, PASSES, SNAP, seed = int(N), int(PASSES), int(SNAP), int(seed)
R, H, CONE_DEG = 0.25, 1.0, 30.0             # R_CHUTE is a parameter (brief: 0.06; scaled sweep: 0.09)
RAD, FUZZ = 0.015, 0.02
CHUTE_Z = -0.10                    # exit plane below the orifice
KE_SETTLE = 1e-6                   # J per pebble (v_rms ~ 9 mm/s)
SETTLE_CAP = 6.0                   # s of sim time
JAM_S = 10.0
SAMPLE_DT = 0.05
Z_CONE = (R - R_CHUTE) / math.tan(math.radians(CONE_DEG))

T_WALL0 = time.time()
rng = random.Random(seed)
os.makedirs(OUTDIR, exist_ok=True)
tag = "mu%.1f_s%d_N%d%s" % (mu, seed, N, TAGX)
LOG = open(os.path.join(OUTDIR, "bed_%s.log" % tag), "w")


def log(msg):
    line = "[%7.1f s wall] %s" % (time.time() - T_WALL0, msg)
    print(line, flush=True)
    LOG.write(line + "\n"); LOG.flush()


# ---------------------------------------------------------------- materials / walls
peb_mat = O.materials.append(FrictMat(young=1e7, poisson=0.3, density=1750,
                                      frictionAngle=math.atan(mu), label="peb"))
wall_mat = O.materials.append(FrictMat(young=1e7, poisson=0.3, density=1750,
                                       frictionAngle=math.atan(mu), label="wall"))

# loose fill column height so that N spheres fit at ~0.22 packing in the inscribed square prism
half = (R - 1.5 * RAD) / math.sqrt(2.0)
v_sph = 4.0 / 3.0 * math.pi * RAD ** 3
fill_h = max(0.2, N * v_sph / 0.22 / (2 * half) ** 2)
wall_h = max(H, fill_h + 0.1)      # cylinder wall is extended above 1.0 m only to hold the loose fill
O.bodies.append(geom.facetCylinder(center=(0, 0, Z_CONE + wall_h / 2), radius=R, height=wall_h,
                                   segmentsNumber=48, wallMask=4, material=wall_mat))
O.bodies.append(geom.facetCone(center=(0, 0, Z_CONE / 2), radiusTop=R, radiusBottom=R_CHUTE,
                               height=Z_CONE, segmentsNumber=48, wallMask=4, material=wall_mat))
plug = O.bodies.append(geom.facetBox(center=(0, 0, -0.02), extents=(R_CHUTE + 0.02, R_CHUTE + 0.02, 0.02),
                                     wallMask=32, material=wall_mat))

sp = pack.SpherePack()
z0 = Z_CONE + 0.02
n_made = sp.makeCloud((-half, -half, z0), (half, half, z0 + fill_h), rMean=RAD, rRelFuzz=FUZZ,
                      num=N, seed=seed)
if n_made < N:
    raise RuntimeError("makeCloud placed %d of %d spheres" % (n_made, N))
ids = list(sp.toSimulation(material=peb_mat))
ids = ids[:N]
pebble_of = {bid: k for k, bid in enumerate(ids)}       # YADE body id -> persistent pebble id

O.engines = [
    ForceResetter(),
    InsertionSortCollider([Bo1_Sphere_Aabb(), Bo1_Facet_Aabb()]),
    InteractionLoop([Ig2_Sphere_Sphere_ScGeom(), Ig2_Facet_Sphere_ScGeom()],
                    [Ip2_FrictMat_FrictMat_FrictPhys()],
                    [Law2_ScGeom_FrictPhys_CundallStrack()]),
    NewtonIntegrator(gravity=(0, 0, -9.81), damping=0.2),
    PyRunner(iterPeriod=1, command="control()", label="ctl"),
    PyRunner(virtPeriod=SAMPLE_DT, command="sample()", label="smp", dead=True),
]
O.dt = 0.8 * utils.PWaveTimeStep()
STEP_CHECK = max(1, int(round(0.01 / O.dt)))
ctl.iterPeriod = STEP_CHECK

state = {"phase": "settle", "t_open": None, "t_last_exit": None, "stop": None, "t_settle_wall": None,
         "wall_active": 0.0, "wall_last": time.time(), "suspend_gaps_s": 0.0}
SUSPEND_GAP_S = 60.0               # control() runs every ~0.1-1 s of wall; a longer gap is a host suspend


def active_wall():
    """Wall seconds excluding host suspends (gaps > SUSPEND_GAP_S between control() calls)."""
    now = time.time()
    gap = now - state["wall_last"]
    if gap > SUSPEND_GAP_S:
        state["suspend_gaps_s"] += gap
    else:
        state["wall_active"] += gap
    state["wall_last"] = now
    return state["wall_active"]
passes = [[] for _ in range(N)]                 # closed passes: (entry_t, exit_t, mean_r, mean_z_rate)
entry_t = np.zeros(N)
last_insert = np.full(N, -1e9)
SETTLE_AFTER_INSERT = 0.5          # s
sum_r = np.zeros(N); sum_vz = np.zeros(N); n_s = np.zeros(N, dtype=np.int64)
snaps, snap_t = [], []
PROG = open(os.path.join(OUTDIR, "progress_%s.csv" % tag), "w")
PROG.write("wall_active_s,flow_sim_s,iter,exits,min_passes,mean_passes,frac_ge1,frac_ge3,frac_ge_all\n")
log("yade %s  numThreads=%d  N=%d mu=%.2f seed=%d dt=%.3e s  fill_h=%.2f m wall_h=%.2f m  host=%s"
    % (yade.config.version, O.numThreads, N, mu, seed, O.dt,
       fill_h, wall_h, socket.gethostname()))


def positions():
    return np.array([O.bodies[b].state.pos for b in ids])


def mean_ke():
    return float(np.mean([0.5 * O.bodies[b].state.mass * O.bodies[b].state.vel.squaredNorm() for b in ids]))


def sample():
    t = O.time
    for k, b in enumerate(ids):
        s = O.bodies[b].state
        p = s.pos
        if p[2] > CHUTE_Z:
            sum_r[k] += math.hypot(p[0], p[1]); sum_vz[k] += s.vel[2]; n_s[k] += 1
    if SNAP and t - state["t_open"] <= SNAP_TMAX:
        snaps.append(positions().astype(np.float32)); snap_t.append(t - state["t_open"])


def insert_points(k, P, t):
    """k non-overlapping points in a thin layer above the free surface.

    The surface is the 99th percentile height of pebbles that are in the bed AND were not inserted
    in the last SETTLE_AFTER_INSERT s: counting pebbles still falling from the previous insertion
    made the insertion height ratchet upward (fixed 2026-10-23; the first N=875 sweep, archived in
    runs/sweep_N875_ratchet/, reached 2.7 m). The layer is clamped below the top of the wall."""
    settled = (P[:, 2] > 0.0) & (t - last_insert >= SETTLE_AFTER_INSERT)
    inbed = P[settled]
    surf = float(np.percentile(inbed[:, 2], 99.0)) if len(inbed) else Z_CONE
    surf = min(surf, Z_CONE + wall_h - 6 * RAD)
    state["surf"] = surf
    if REINSERT == "central":
        rr_all = np.hypot(P[:, 0], P[:, 1])
        loc = P[settled & (rr_all < R_LOAD + 3 * RAD)]
        if len(loc) >= 5:                       # local surface under the loading tube
            surf = min(float(np.percentile(loc[:, 2], 90.0)), Z_CONE + wall_h - 6 * RAD)
            state["surf"] = surf
    top = P[P[:, 2] > surf - 4 * RAD]          # overlap check against ALL pebbles near/above the surface
    placed = []
    rmax = R - 1.2 * RAD
    for _ in range(k):
        for attempt in range(400):
            lift = 2 * RAD * (1 + attempt // 100)          # widen the layer if it is crowded
            z = surf + 2 * RAD + rng.uniform(0, lift)
            rr = (R_LOAD - RAD if REINSERT == "central" else rmax) * math.sqrt(rng.random()); th = rng.uniform(0, 2 * math.pi)
            q = np.array([rr * math.cos(th), rr * math.sin(th), z])
            others = np.vstack([top] + ([np.array(placed)] if placed else []))
            if len(others) == 0 or np.min(np.linalg.norm(others - q, axis=1)) > 2.1 * RAD * (1 + FUZZ):
                placed.append(q); break
        else:
            if REINSERT == "central":      # tube crowded: stack higher inside the tube (free fall into the pile)
                for attempt in range(400):
                    z = surf + 2 * RAD + rng.uniform(4 * RAD, 40 * RAD)
                    rr = (R_LOAD - RAD) * math.sqrt(rng.random()); th = rng.uniform(0, 2 * math.pi)
                    q = np.array([rr * math.cos(th), rr * math.sin(th), min(z, Z_CONE + wall_h - 2 * RAD)])
                    others = np.vstack([top] + ([np.array(placed)] if placed else []))
                    if np.min(np.linalg.norm(others - q, axis=1)) > 2.1 * RAD * (1 + FUZZ):
                        placed.append(q); break
                else:
                    raise RuntimeError("could not place pebble in loading tube")
                continue
            raise RuntimeError("could not place pebble above the surface")
    return placed


def finish(rule):
    state["stop"] = rule
    O.pause()


def control():
    t = O.time
    aw = active_wall()
    if state["phase"] == "settle":
        if mean_ke() < KE_SETTLE or t > SETTLE_CAP:
            for f in plug:
                O.bodies.erase(f)
            state.update(phase="flow", t_open=t, t_last_exit=t,
                         t_settle=t, t_settle_wall=time.time() - T_WALL0)
            entry_t[:] = t
            smp.dead = False
            log("settled at t=%.2f s (mean KE %.2e J, cap hit: %s); orifice open" % (t, mean_ke(), t > SETTLE_CAP))
        return
    P = positions()
    out = np.flatnonzero(P[:, 2] < CHUTE_Z)
    if len(out):
        state["t_last_exit"] = t
        pts = insert_points(len(out), P, t)
        for k, q in zip(out, pts):
            m = max(n_s[k], 1)
            passes[k].append((entry_t[k], t, sum_r[k] / m if n_s[k] else float("nan"),
                              sum_vz[k] / m if n_s[k] else float("nan")))
            s = O.bodies[ids[k]].state
            s.pos = tuple(q); s.vel = (0, 0, 0); s.angVel = (0, 0, 0)
            entry_t[k] = t; sum_r[k] = 0.0; sum_vz[k] = 0.0; n_s[k] = 0
            last_insert[k] = t
    done = np.array([len(p) for p in passes])
    if O.iter % (STEP_CHECK * 50) == 0:
        PROG.write("%.2f,%.4f,%d,%d,%.4f,%.4f,%.4f,%.4f,%.4f\n" % (
            aw, t - state["t_open"], O.iter, int(done.sum()), done.min(), done.mean(),
            np.mean(done >= 1), np.mean(done >= 3), np.mean(done >= PASSES))); PROG.flush()
    if O.iter % (STEP_CHECK * 500) == 0:
        log("t-t_open=%.1f s  min passes=%d  frac>=%d: %.3f  exits so far=%d  surf=%.3f m  zmax=%.3f m"
            % (t - state["t_open"], done.min(), PASSES, np.mean(done >= PASSES), int(done.sum()),
               state.get("surf", float("nan")), float(P[:, 2].max())))
    if done.min() >= PASSES:
        finish("all_passes")
    elif t - state["t_open"] >= TCAP:
        finish("sim_cap")
    elif aw >= WALL_CAP_S:
        finish("wall_cap")
    elif t - state["t_last_exit"] >= JAM_S:
        finish("jammed")


if os.environ.get("BED_PROFILE_ITERS"):
    from yade import timing
    O.timingEnabled = True
    t0 = time.time()
    O.run(int(os.environ["BED_PROFILE_ITERS"]), True)
    log("PROFILE %d iters in %.1f s wall (%.1f it/s), interactions=%d real=%d"
        % (O.iter, time.time() - t0, O.iter / (time.time() - t0), len(O.interactions), O.interactions.countReal()))
    timing.stats()
    raise SystemExit(0)
O.run()
O.wait()

wall = time.time() - T_WALL0
done = np.array([len(p) for p in passes])
active_wall()
meta = {"mu": float(mu), "seed": seed, "N": N, "PASSES": PASSES, "dt": O.dt, "iterations": O.iter,
        "wall_active_s": state["wall_active"], "suspend_gaps_s": state["suspend_gaps_s"],
        "sim_time_total": O.time, "t_open": state["t_open"], "settle_sim_s": state["t_open"],
        "settle_wall_s": state["t_settle_wall"], "flow_sim_s": O.time - state["t_open"],
        "wall_s": wall, "numThreads": O.numThreads, "stopping_rule": state["stop"],
        "frac_ge_passes": float(np.mean(done >= PASSES)), "min_passes": int(done.min()),
        "total_passes": int(done.sum()), "yade_version": yade.config.version,
        "reinsert": REINSERT, "r_load": R_LOAD, "R": R, "H_nominal": H, "wall_h": wall_h, "R_chute": R_CHUTE, "cone_deg": CONE_DEG,
        "z_cone": Z_CONE, "radius": RAD, "fuzz": FUZZ, "young": 1e7, "density": 1750, "damping": 0.2,
        "chute_z": CHUTE_Z, "sample_dt": SAMPLE_DT, "ke_settle": KE_SETTLE}
import h5py  # noqa: E402
with h5py.File(os.path.join(OUTDIR, "bed_%s.h5" % tag), "w") as h:
    for k, v in meta.items():
        h.attrs[k] = v
    g = h.create_group("pebbles")
    for k in range(N):
        g.create_dataset("%d/passes" % k, data=np.array(passes[k], dtype=np.float64).reshape(-1, 4))
    g.attrs["columns"] = "entry_t,exit_t,mean_r,mean_z_rate"
if SNAP and snaps:
    with h5py.File(os.path.join(OUTDIR, "positions_%s.h5" % tag), "w") as h:
        h.create_dataset("pos", data=np.stack(snaps), compression="gzip")
        h.create_dataset("t", data=np.array(snap_t))
        h.attrs.update({"R": R, "z_cone": Z_CONE, "R_chute": R_CHUTE, "radius": RAD, "N": N})
log("DONE " + json.dumps(meta))
LOG.close()
