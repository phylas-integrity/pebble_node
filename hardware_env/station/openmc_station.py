"""OpenMC CSG model of the reference BUMS station, built only from params.yaml.

Run inside the openmc docker image (see run_openmc.sh / tests/test_station.py):
    python openmc_station.py --variant station --out xml/station [--plots plots] [--run]
    python openmc_station.py --variant ornl_benchmark --out xml/ornl_benchmark     (geometry only; TH.1a runs it)
Units: params.yaml is in mm, OpenMC is in cm (conversion in c()).
Axes: origin = measured pebble centre, +x = collimator axis, z = chute axis (up).
Photon-only transport; neutron/gamma sources are set by the caller (default: point 661.657 keV at origin).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import openmc  # noqa: E402
from station_params import Params  # noqa: E402

CS137_E = 0.661657e6  # eV, Cs-137 / Ba-137m gamma line (ENSDF), used only as a smoke-run energy


def c(mm):
    return float(mm) / 10.0


class Surf:
    """Surface cache so coincident planes are one object (avoids duplicate-surface overlaps)."""

    def __init__(self):
        self.cache = {}

    def _get(self, key, make):
        key = (key[0],) + tuple(round(float(k), 6) for k in key[1:])
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]

    def xp(self, x):
        return self._get(("xp", x), lambda: openmc.XPlane(x0=c(x)))

    def yp(self, y):
        return self._get(("yp", y), lambda: openmc.YPlane(y0=c(y)))

    def zp(self, z):
        return self._get(("zp", z), lambda: openmc.ZPlane(z0=c(z)))

    def xcyl(self, r):
        return self._get(("xc", r), lambda: openmc.XCylinder(r=c(r)))

    def zcyl(self, r):
        return self._get(("zc", r), lambda: openmc.ZCylinder(r=c(r)))

    def sph(self, x, y, z, r):
        return self._get(("s", x, y, z, r), lambda: openmc.Sphere(x0=c(x), y0=c(y), z0=c(z), r=c(r)))

    def zcone(self, apex_z, slope):
        return self._get(("cn", apex_z, slope), lambda: openmc.ZCone(z0=c(apex_z), r2=slope ** 2))


def xslab(S, x0, x1):
    return +S.xp(x0) & -S.xp(x1)


def zslab(S, z0, z1):
    return +S.zp(z0) & -S.zp(z1)


def box(S, x0, x1, y0, y1, z0, z1):
    return xslab(S, x0, x1) & +S.yp(y0) & -S.yp(y1) & zslab(S, z0, z1)


def make_materials():
    M = {}
    # Sources: densities per brief (graphite 1.75, steel 7.85, W 19.3, Pb 11.35, Al 2.70, Ge 5.32, concrete 2.30 g/cm3).
    # Concrete: NIST STAR "Concrete, Ordinary" mass fractions. Air: NIST STAR "Air, Dry (near sea level)". Steel: ASSUMED carbon steel.
    g = openmc.Material(name="graphite"); g.add_element("C", 1.0, "wo"); g.set_density("g/cm3", 1.75); M["graphite"] = g
    s = openmc.Material(name="steel"); s.add_element("Fe", 0.985, "wo"); s.add_element("Mn", 0.010, "wo"); s.add_element("C", 0.005, "wo")
    s.set_density("g/cm3", 7.85); M["steel"] = s
    w = openmc.Material(name="tungsten"); w.add_element("W", 1.0, "wo"); w.set_density("g/cm3", 19.3); M["W"] = w
    pb = openmc.Material(name="lead"); pb.add_element("Pb", 1.0, "wo"); pb.set_density("g/cm3", 11.35); M["Pb"] = pb
    al = openmc.Material(name="aluminium"); al.add_element("Al", 1.0, "wo"); al.set_density("g/cm3", 2.70); M["Al"] = al
    ge = openmc.Material(name="germanium"); ge.add_element("Ge", 1.0, "wo"); ge.set_density("g/cm3", 5.32); M["Ge"] = ge
    cc = openmc.Material(name="concrete");
    for el, wf in (("H", 0.010), ("O", 0.532), ("Na", 0.029), ("Mg", 0.002), ("Al", 0.034), ("Si", 0.337),
                   ("K", 0.013), ("Ca", 0.044), ("Fe", 0.014)):
        cc.add_element(el, wf, "wo")
    cc.set_density("g/cm3", 2.30); M["concrete"] = cc
    air = openmc.Material(name="air")
    for el, wf in (("C", 0.000124), ("N", 0.755268), ("O", 0.231781), ("Ar", 0.012827)):
        air.add_element(el, wf, "wo")
    air.set_density("g/cm3", 1.205e-3); M["air"] = air
    return M


class Builder:
    def __init__(self, P):
        self.P = P
        self.S = Surf()
        self.M = make_materials()
        self.cells = []
        self.named = {}

    def cell(self, name, region, mat=None):
        cl = openmc.Cell(name=name, region=region)
        if mat is not None:
            cl.fill = self.M[mat]
        self.cells.append(cl)
        self.named[name] = cl
        return cl


def build_station(P):
    v = P.v
    B = Builder(P)
    S = B.S
    # ---- derived positions (from params.yaml) ----
    xt = v("x_throat_centre"); xfb = v("x_flange_back"); xtr = v("turntable_radius"); xcb = v("beam_steel_outer_x")
    xce = v("x_coll_end"); xpf = v("x_pb_front"); xcv = v("x_cavity_end"); xpb = v("x_pb_back")
    rpb = v("pb_outer_radius"); rcav = v("pb_cavity_radius")
    rb = v("bore_radius"); rc = v("chute_id") / 2; ro = v("chute_outer_radius")
    th = v("turntable_height") / 2
    taper = v("taper_length")
    ztop = v("tube_top_z"); zbot = v("tube_bottom_z")
    # ---- building and rooms ----
    bx0, bx1 = v("eq_x_outer"), v("bums_x_outer"); hy = v("building_half_y")
    bz0, bz1 = v("floor_bottom_z"), v("roof_top_z")
    ry = v("room_y") / 2
    eq = box(S, v("eq_x_min"), xfb, -ry, ry, v("floor_z"), v("ceiling_z"))
    bums = box(S, v("bums_x_min"), v("bums_x_max"), -ry, ry, v("floor_z"), v("ceiling_z"))
    bld = box(S, bx0, bx1, -hy, hy, bz0, bz1)
    m = v("world_margin")
    wx0, wx1 = bx0 - m, bx1 + m
    wy = hy + m
    wz0, wz1 = bz0 - m, bz1 + m
    world = (+S.xp(wx0) & -S.xp(wx1) & +S.yp(-wy) & -S.yp(wy) & +S.zp(wz0) & -S.zp(wz1))
    for sf in (S.xp(wx0), S.xp(wx1), S.yp(-wy), S.yp(wy), S.zp(wz0), S.zp(wz1)):
        sf.boundary_type = "vacuum"
    # ---- chute, turntable, flange ----
    cyl_w = S.xcyl(v("coll_outer_dia") / 2)
    cyl_bore = S.xcyl(v("coll_bore_dia") / 2)
    cyl_thr = S.xcyl(v("throat_dia") / 2)
    cyl_fl = S.xcyl(v("flange_radius"))
    cyl_cb = S.xcyl(v("counterbore_d4") / 2)
    T = -S.zcyl(ro) & zslab(S, zbot, ztop)                    # whole tube envelope (r < outer radius)
    D = -S.zcyl(xtr) & zslab(S, -th, th)                       # turntable envelope
    CB = -cyl_cb & xslab(S, xcb, xtr)                          # counter-bore
    F = -cyl_fl & xslab(S, xtr, xfb)                           # sealing flange envelope
    wall_hole = -cyl_w & xslab(S, xfb, v("bums_x_min"))
    # tally sphere centres
    ptal = v("tally_radius")
    P_pos = {
        "P1": (v("p1_x"), v("p1_y"), 0.0),
        "P2": (-v("p2_radial_offset"), 0.0, v("p2_along_chute")),
        "P3": (v("p3_x"), 0.0, 0.0),
        "P4_equipment_room": (-v("p4_distance"), 0.0, 0.0),
        "P5": (v("p5_distance"), 0.0, 0.0),
        "P4b": (v("p4b_distance"), 0.0, 0.0),
    }
    spheres = {k: S.sph(*xyz, ptal) for k, xyz in P_pos.items()}
    cab_h = v("cabinet_size") / 2
    p4 = P_pos["P4_equipment_room"]
    cab_out = box(S, p4[0] - cab_h, p4[0] + cab_h, -cab_h, cab_h, -cab_h, cab_h)
    ci = v("cabinet_inner") / 2
    cab_in = box(S, p4[0] - ci, p4[0] + ci, -ci, ci, -ci, ci)
    p4b = P_pos["P4b"]
    cabb_out = box(S, p4b[0] - cab_h, p4b[0] + cab_h, -cab_h, cab_h, -cab_h, cab_h)
    cabb_in = box(S, p4b[0] - ci, p4b[0] + ci, -ci, ci, -ci, ci)

    # concrete
    B.cell("concrete", bld & ~eq & ~bums & ~wall_hole, "concrete")
    B.cell("outside_air", world & ~bld & ~(-spheres["P5"]), "air")
    # equipment room
    B.cell("eq_air", eq & ~T & ~D & ~CB & ~F & ~cab_out & ~(-spheres["P2"]), "air")
    # turntable disk: steel, bore, counter-bore removed
    B.cell("turntable", D & +S.zcyl(rb) & ~CB, "steel")
    B.cell("counterbore_air", CB, "air")
    B.cell("flange", F & +cyl_bore, "steel")
    # tapers (cones: radius = rb + (rc-rb)*(|z|-th)/taper)
    slope = (rc - rb) / taper
    cone_up = S.zcone(th - rb / slope, slope)      # apex below, upper nappe covers th..th+taper
    cone_dn = S.zcone(-th + rb / slope, slope)
    B.cell("taper_steel_up", zslab(S, th, th + taper) & +cone_up & -S.zcyl(ro), "steel")
    B.cell("taper_steel_dn", zslab(S, -th - taper, -th) & +cone_dn & -S.zcyl(ro), "steel")
    B.cell("tube_steel_up", zslab(S, th + taper, ztop) & +S.zcyl(rc) & -S.zcyl(ro), "steel")
    B.cell("tube_steel_dn", zslab(S, zbot, -th - taper) & +S.zcyl(rc) & -S.zcyl(ro), "steel")
    # pebbles
    pr, fr = v("pebble_radius"), v("fuel_zone_radius")
    pitch = v("queue_pitch")
    zs = [0.0] + [pitch * k for k in range(1, int(v("queue_above")) + 1)] + [-pitch * k for k in range(1, int(v("queue_below")) + 1)]
    names = ["pebble_0"] + [f"q_up_{k}" for k in range(1, int(v("queue_above")) + 1)] + [f"q_dn_{k}" for k in range(1, int(v("queue_below")) + 1)]
    peb_out = {}
    for nm, z in zip(names, zs):
        so, si = S.sph(0, 0, z, pr), S.sph(0, 0, z, fr)
        peb_out[nm] = -so
        B.cell(nm + "_fuel", -si, "graphite")
        B.cell(nm + "_shell", -so & +si, "graphite")
    qs_up = [peb_out[n] for n in names if n.startswith("q_up")]
    qs_dn = [peb_out[n] for n in names if n.startswith("q_dn")]
    # chute interior air
    def minus(reg, lst):
        for r in lst:
            reg = reg & ~r
        return reg
    B.cell("chute_air_mid", minus(-S.zcyl(rb) & zslab(S, -th, th), [peb_out["pebble_0"]]), "air")
    B.cell("chute_air_taper_up", zslab(S, th, th + taper) & -cone_up, "air")
    B.cell("chute_air_taper_dn", zslab(S, -th - taper, -th) & -cone_dn, "air")
    B.cell("chute_air_up", minus(-S.zcyl(rc) & zslab(S, th + taper, ztop), qs_up), "air")
    B.cell("chute_air_dn", minus(-S.zcyl(rc) & zslab(S, zbot, -th - taper), qs_dn), "air")
    # collimator: W body with bore (air) and throat (air)
    thl = v("throat_len") / 2
    reg_a = -cyl_bore & xslab(S, xtr, xt - thl)
    reg_t = -cyl_thr & xslab(S, xt - thl, xt + thl)
    reg_b = -cyl_bore & xslab(S, xt + thl, xce)
    B.cell("coll_bore_a", reg_a, "air")
    B.cell("coll_throat", reg_t, "air")
    B.cell("coll_bore_b", reg_b, "air")
    B.cell("collimator_W", -cyl_w & xslab(S, xfb, xce) & ~reg_a & ~reg_t & ~reg_b, "W")
    # Pb chamber
    cyl_pb = S.xcyl(rpb); cyl_cav = S.xcyl(rcav)
    B.cell("pb_front_plate", -cyl_pb & +cyl_w & xslab(S, xpf, xce), "Pb")
    B.cell("pb_shell", -cyl_pb & +cyl_cav & xslab(S, xce, xcv), "Pb")
    B.cell("pb_back_plate", -cyl_pb & xslab(S, xcv, xpb), "Pb")
    # detector
    xcf, xcbk = v("x_cap_front"), v("x_cap_back")
    rcap = v("cap_dia") / 2; cw = v("cap_wall")
    capenv = -S.xcyl(rcap) & xslab(S, xcf, xcbk)
    capin = -S.xcyl(rcap - cw) & xslab(S, xcf + cw, xcbk - cw)
    xq0, xq1 = v("x_crystal_front"), v("x_crystal_back")
    crys_env = -S.xcyl(v("crystal_dia") / 2) & xslab(S, xq0, xq1)
    pole = -S.xcyl(v("pole_dia") / 2) & xslab(S, xq1 - v("pole_len"), xq1)
    crys = crys_env & ~pole
    B.cell("al_cap", capenv & ~capin, "Al")
    B.cell("ge_crystal", crys, "Ge")
    B.cell("cap_vacuum", capin & ~crys, None)
    rcan = v("can_dia") / 2; cwl = v("can_wall"); xcan1 = v("x_can_back")
    canenv = -S.xcyl(rcan) & xslab(S, xcbk, xcan1)
    canin = -S.xcyl(rcan - cwl) & xslab(S, xcbk + cwl, xcan1 - cwl)
    B.cell("can_steel", canenv & ~canin, "steel")
    B.cell("can_air", canin, "air")
    cavity = -cyl_cav & xslab(S, xce, xcv)
    B.cell("pb_cavity_air", cavity & ~capenv & ~canenv, "air")
    # BUMS room air
    Wenv = -cyl_w & xslab(S, v("bums_x_min"), xce)
    PbEnv = -cyl_pb & xslab(S, xpf, xpb)
    B.cell("bums_air", bums & ~Wenv & ~PbEnv & ~cabb_out & ~(-spheres["P1"]) & ~(-spheres["P3"]), "air")
    # cabinet
    B.cell("cabinet_steel", cab_out & ~cab_in, "steel")
    B.cell("cabinet_air", cab_in & ~(-spheres["P4_equipment_room"]), "air")
    B.cell("cabinet_P4b_steel", cabb_out & ~cabb_in, "steel")
    B.cell("cabinet_P4b_air", cabb_in & ~(-spheres["P4b"]), "air")
    # tally cells
    for k, sp in spheres.items():
        B.cell(f"tally_{k}", -sp, "air")
    # wall hole is filled by W/bores and Pb plates only up to x=bums_x_min..xce; the hole (r<50) in the wall is fully W
    geom = openmc.Geometry(openmc.Universe(cells=B.cells))
    return B, geom, P_pos, names, zs


def build_benchmark(P):
    """ORNL SPR-2023/2988 hook: pebble alone, HPGe-equivalent tally sphere at 100 cm, concrete floor 100 cm below."""
    v = P.v
    B = Builder(P)
    S = B.S
    d = v("bench_distance")
    floor_top = -d
    floor_bot = -d - v("floor_thk")
    ext = d + v("world_margin") * 2
    world = +S.xp(-ext) & -S.xp(ext) & +S.yp(-ext) & -S.yp(ext) & +S.zp(floor_bot) & -S.zp(ext)
    for sf in (S.xp(-ext), S.xp(ext), S.yp(-ext), S.yp(ext), S.zp(floor_bot), S.zp(ext)):
        sf.boundary_type = "vacuum"
    pr, fr = v("pebble_radius"), v("fuel_zone_radius")
    so, si = S.sph(0, 0, 0, pr), S.sph(0, 0, 0, fr)
    ts = S.sph(d, 0, 0, v("bench_tally_radius"))
    B.cell("pebble_0_fuel", -si, "graphite")
    B.cell("pebble_0_shell", -so & +si, "graphite")
    B.cell("floor_concrete", zslab(S, floor_bot, floor_top) & +S.xp(-ext) & -S.xp(ext) & +S.yp(-ext) & -S.yp(ext), "concrete")
    B.cell("tally_bench", -ts, "air")
    B.cell("air", +S.zp(floor_top) & -S.zp(ext) & +S.xp(-ext) & -S.xp(ext) & +S.yp(-ext) & -S.yp(ext) & +so & ~(-ts), "air")
    geom = openmc.Geometry(openmc.Universe(cells=B.cells))
    return B, geom


def point_source(E=CS137_E):
    return openmc.IndependentSource(space=openmc.stats.Point((0, 0, 0)), energy=openmc.stats.Discrete([E], [1.0]),
                                    particle="photon")


def settings(particles, batches, threads_note=None, seed=1):
    st = openmc.Settings()
    st.run_mode = "fixed source"
    st.photon_transport = True
    st.particles = particles
    st.batches = batches
    st.source = [point_source()]
    st.cutoff = {"energy_photon": 1.0e4}
    st.seed = seed
    st.output = {"tallies": False}
    return st


def tallies_station(B, P, P_pos):
    cf = {k: openmc.CellFilter(B.named[f"tally_{k}"]) for k in P_pos}
    tl = openmc.Tallies()
    ef = openmc.EnergyFilter([1e3, 1e5, 6.4e5, 6.7e5, 1e7])
    pf = openmc.ParticleFilter(["photon"])
    for k, f in cf.items():
        t = openmc.Tally(name=f"flux_{k}"); t.filters = [f, pf]; t.scores = ["flux"]; tl.append(t)
        t2 = openmc.Tally(name=f"fluxE_{k}"); t2.filters = [f, pf, ef]; t2.scores = ["flux"]; tl.append(t2)
    v = P.v
    mesh = openmc.RegularMesh(name="xz_10cm")
    dx = 100.0
    x0, x1 = v("eq_x_outer"), v("bums_x_outer")
    z0, z1 = v("floor_bottom_z"), v("roof_top_z")
    nx, nz = int(round((x1 - x0) / dx)), int(round((z1 - z0) / dx))
    mesh.dimension = (nx, 1, nz)
    mesh.lower_left = (c(x0), -c(dx) / 2, c(z0))
    mesh.upper_right = (c(x0) + nx * c(dx), c(dx) / 2, c(z0) + nz * c(dx))
    mt = openmc.Tally(name="mesh_xz_flux"); mt.filters = [openmc.MeshFilter(mesh), pf]; mt.scores = ["flux"]; tl.append(mt)
    return tl


def bbox_report(B):
    out = {}
    for nm, cl in B.named.items():
        bb = cl.bounding_box
        lo, hi = [float(x) * 10.0 for x in bb.lower_left], [float(x) * 10.0 for x in bb.upper_right]
        out[nm] = {"lower_mm": lo, "upper_mm": hi}
    return out


def export(model_parts, outdir):
    os.makedirs(outdir, exist_ok=True)
    geom, mats, st, tl = model_parts
    geom.export_to_xml(os.path.join(outdir, "geometry.xml"))
    mats.export_to_xml(os.path.join(outdir, "materials.xml"))
    st.export_to_xml(os.path.join(outdir, "settings.xml"))
    if tl is not None:
        tl.export_to_xml(os.path.join(outdir, "tallies.xml"))


def plots(geom, mats, P, outdir, mm_per_px_scale=None):
    """xz plane through the axis (y=0) and xy plane at axis height (z=0); fixed 'mm per pixel' so overlays register."""
    os.makedirs(outdir, exist_ok=True)
    cwd = os.getcwd()
    # views: A (xz) covers x[-200,1100], z[-650,1400]; B (xy) covers the building. pixel pitch 1 mm for A, 5 mm for B.
    specs = []
    v = P.v
    specs.append(("xz_viewA", "xz", ((-200, 1100), (-650, 1400)), 1.0))
    specs.append(("xy_viewB", "xy", ((v("eq_x_outer") - 200, v("bums_x_outer") + 200), (-v("building_half_y") - 200, v("building_half_y") + 200)), 5.0))
    specs.append(("xz_building", "xz", ((v("eq_x_outer") - 200, v("bums_x_outer") + 200), (v("floor_bottom_z") - 200, v("roof_top_z") + 200)), 5.0))
    pl = []
    for name, basis, ((a0, a1), (b0, b1)), res in specs:
        p = openmc.Plot()
        p.filename = name
        p.basis = basis
        p.origin = ((a0 + a1) / 20.0, 0, (b0 + b1) / 20.0) if basis == "xz" else ((a0 + a1) / 20.0, (b0 + b1) / 20.0, 0.0)
        p.width = ((a1 - a0) / 10.0, (b1 - b0) / 10.0)
        p.pixels = (int(round((a1 - a0) / res)), int(round((b1 - b0) / res)))
        p.color_by = "material"
        p.show_overlaps = True
        p.overlap_color = (255, 0, 0)
        p.colors = {}
        pl.append(p)
    return pl


def smoke_report(P, variant):
    sp = openmc.StatePoint(sorted(__import__("glob").glob("statepoint.*.h5"))[-1])
    out = {"variant": variant, "particles": int(sp.n_particles), "batches": int(sp.n_batches), "units": "photons per cm2 per source photon (track-length flux / cell volume)"}
    vol = 4.0 / 3.0 * np.pi * c(P.v("tally_radius")) ** 3
    if variant == "station":
        for k in ("P1", "P2", "P3", "P4_equipment_room", "P4b", "P5"):
            t = sp.get_tally(name=f"flux_{k}")
            m, sd = float(t.mean.ravel()[0]) / vol, float(t.std_dev.ravel()[0]) / vol
            out[k] = {"fluence_per_src_cm2": m, "std_dev": sd, "rel_err": (sd / m if m > 0 else None)}
    with open("smoke_flux.json", "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="station", choices=["station", "ornl_benchmark"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--particles", type=int, default=100000)
    ap.add_argument("--batches", type=int, default=10)
    ap.add_argument("--plots", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--no-debug", action="store_true", help="skip -g geometry-debug (overlap check on the fly) for speed")
    ap.add_argument("--params", default=None)
    a = ap.parse_args()
    P = Params(a.params) if a.params else Params()
    out = a.out or os.path.join(HERE, "xml", a.variant)
    os.makedirs(out, exist_ok=True)
    os.chdir(out)
    if a.variant == "station":
        B, geom, P_pos, names, zs = build_station(P)
        tl = tallies_station(B, P, P_pos)
        info = {"tally_positions_mm": P_pos, "pebbles": dict(zip(names, zs))}
    else:
        B, geom = build_benchmark(P)
        tl = openmc.Tallies()
        t = openmc.Tally(name="flux_bench"); t.filters = [openmc.CellFilter(B.named["tally_bench"]), openmc.ParticleFilter(["photon"])]; t.scores = ["flux"]; tl.append(t)
        info = {"note": "ornl_benchmark variant: geometry only; comparison against S5 is TH.1a's job"}
    mats = openmc.Materials(set(cl.fill for cl in B.cells if cl.fill is not None))
    mats = openmc.Materials(sorted(mats, key=lambda m: m.name))
    st = settings(a.particles, a.batches)
    export((geom, mats, st, tl), ".")
    rep = {"params_hash": P.hash, "variant": a.variant, "bbox_mm": bbox_report(B), **info}
    with open("cells_bbox.json", "w") as f:
        json.dump(rep, f, indent=1)
    print("wrote", os.getcwd(), "cells:", len(B.cells))
    if a.plots:
        pl = plots(geom, mats, P, ".")
        openmc.Plots(pl).export_to_xml(".")
        openmc.plot_geometry(path_input=".")
    if a.run:
        import glob
        for f in glob.glob("statepoint.*.h5"):
            os.remove(f)
        openmc.run(path_input=".", threads=2, geometry_debug=not a.no_debug)
        smoke_report(P, a.variant)


if __name__ == "__main__":
    main()
