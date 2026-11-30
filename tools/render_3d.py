"""Regenerate the 3D renders and animations in docs/_static/img/ (3d_*.png, anim_*.gif).

Run from the repository root, in an environment with tools/requirements-viz.txt installed:

    python tools/render_3d.py            # everything
    python tools/render_3d.py station    # one target: station, detector, stop, pebble, building, bed,
                                         #             orbit, measure

Dependencies (tools/requirements-viz.txt): pyvista (VTK, off-screen rendering), numpy, scipy, matplotlib
(labels and the spectrum panel), pyyaml, h5py, pillow (PNG and GIF writing). No OpenMC is needed: the geometry is rebuilt
here from the same numbers that hardware_env/station/openmc_station.py reads.

Data sources (read only; nothing is written outside docs/_static/img/):
    hardware_env/station/params.yaml     every station and pebble dimension (params and derived blocks),
                                         with its S1..S8 / ASSUMED source tag
    dem/bed.py                           vessel geometry of the DEM bed (R, cone angle, chute radius, pebble
                                         radius) and the T7.1 pebble count, parsed from the source text
    results/T7.1.json                    N of the measured 10k run
    measurement/spectra_toy.h5           one simulated HPGe spectrum (toy scale) for the measurement animation

Honesty rules applied in every image:
    * no dimension is typed in this script; station numbers come from params.yaml, bed numbers from dem/bed.py;
    * each label carries the params.yaml source tag ([S2], [ASSUMED], ...);
    * the bed packing is NOT a DEM snapshot (no positions are stored in this repository): it is an
      illustrative random packing made here by overlap relaxation, and the image says so;
    * TRISO particles are not modelled anywhere in this repository, so the pebble image does not draw them;
    * the animation timing (pebble motion, count-up speed) is schematic and says so.
"""
import io
import json
import math
import os
import re
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "docs", "_static", "img")
PARAMS = os.path.join(REPO, "hardware_env", "station", "params.yaml")
BED_PY = os.path.join(REPO, "dem", "bed.py")
T71 = os.path.join(REPO, "results", "T7.1.json")
SPECTRA = os.path.join(REPO, "measurement", "spectra_toy.h5")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pyvista as pv  # noqa: E402
import vtk  # noqa: E402
import yaml  # noqa: E402
from PIL import Image  # noqa: E402

pv.OFF_SCREEN = True

# ---------------------------------------------------------------------------------------------------- style
# Material colours follow hardware_env/station/station_drawing.py (COL), slightly deepened for 3D shading.
COL = {"steel": "#b9bec6", "W": "#5d6470", "Pb": "#8aa0c0", "Al": "#dfe6ec", "Ge": "#e6c36a",
       "concrete": "#d9d4c7", "graphite": "#4a4a4a", "fuel": "#8a8a8a", "Cu": "#c98a5a", "tally": "#e0605a"}
BG = "#eef0f3"          # light neutral card: readable on GitHub light and dark themes
INK = "#1f2328"
MUTED = "#57606a"
ACCENT = "#c0392b"
FONT = "DejaVu Sans"
plt.rcParams.update({"font.family": FONT, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED})


# ---------------------------------------------------------------------------------------------------- data
class Params:
    """params.yaml reader: value, tag, plus the file hash used in every footer."""

    def __init__(self, path=PARAMS):
        import hashlib
        with open(path, "rb") as f:
            raw = f.read()
        self.hash = hashlib.sha256(raw).hexdigest()[:12]
        d = yaml.safe_load(raw.decode("utf-8"))
        self.e = dict(d["params"])
        self.e.update(d.get("derived") or {})
        self.rev = d["meta"]["revision"]

    def v(self, k):
        return float(self.e[k]["value"])

    def t(self, k):
        return self.e[k]["source"]

    def lab(self, k, fmt="{:g}"):
        """'60 mm [S2]' style text for a parameter."""
        return (fmt + " {} [{}]").format(self.v(k), self.e[k]["unit"], self.t(k))


def bed_constants():
    """Vessel constants parsed from dem/bed.py (the numbers live there, not here)."""
    src = open(BED_PY, encoding="utf-8").read()
    m = re.search(r"^R, H, CONE_DEG = ([\d.]+), ([\d.]+), ([\d.]+)", src, re.M)
    R, H, cone = (float(x) for x in m.groups())
    rad, fuzz = (float(x) for x in re.search(r"^RAD, FUZZ = ([\d.]+), ([\d.]+)", src, re.M).groups())
    chute_z = float(re.search(r"^CHUTE_Z = (-?[\d.]+)", src, re.M).group(1))
    r_chute = float(re.search(r"R_CHUTE=([\d.]+)", src).group(1))
    r_load = float(re.search(r'R_LOAD = float\(_env.get\("R_LOAD", ([\d.]+)\)\)', src).group(1))
    with open(T71, encoding="utf-8") as f:
        t71 = json.load(f)
    n = None
    for key in ("measured_10k",):
        if key in t71 and isinstance(t71[key], dict):
            n = t71[key].get("N")
    if n is None:
        mm = re.search(r"N(\d{4,6})", json.dumps(t71))
        n = int(mm.group(1)) if mm else 10000
    return dict(R=R, H=H, cone=cone, rad=rad, fuzz=fuzz, chute_z=chute_z, r_chute=r_chute, r_load=r_load, N=int(n))


# ---------------------------------------------------------------------------------------------------- geometry
def _poly(points2d):
    """Closed polygon in the (r, axial) plane, stored as (r, 0, axial) for extrude_rotate about z."""
    pts = np.array([[r, 0.0, a] for r, a in points2d], float)
    faces = np.hstack([[len(pts)], np.arange(len(pts))])
    return pv.PolyData(pts, faces=faces)


def revolve(profile, axis="z", angle=180.0, res=None, start=0.0):
    """Solid of revolution of a (r, axial) profile; sweep starts at +x (z axis) and turns towards +y."""
    res = res or max(8, int(angle / 2))
    m = _poly(profile).extrude_rotate(resolution=res, angle=angle, capping=True)
    if start:
        m = m.rotate_z(start, inplace=False)
    if axis == "x":
        m = m.rotate_y(90, inplace=False)          # maps the z axis onto +x, keeps y
    # no clean(): merging the on-axis points leaves zero-area slivers that shade as black fan lines
    m = m.triangulate()
    return m.compute_normals(feature_angle=35, split_vertices=True, auto_orient_normals=False)


def annulus(r0, r1, a0, a1):
    return [(r0, a0), (r1, a0), (r1, a1), (r0, a1)]


def disk(r, a0, a1):
    return [(0.0, a0), (r, a0), (r, a1), (0.0, a1)]


def sphere_profile(r_out, r_in=0.0, n=64):
    th = np.linspace(-np.pi / 2, np.pi / 2, n)
    outer = [(r_out * np.cos(t), r_out * np.sin(t)) for t in th]
    if r_in > 0:
        inner = [(r_in * np.cos(t), r_in * np.sin(t)) for t in th[::-1]]
        return outer + inner
    return outer


def sdf_mesh(fn, bounds, h):
    """Contour of a signed-distance function (negative inside) on a regular grid."""
    (x0, x1), (y0, y1), (z0, z1) = bounds
    nx, ny, nz = (int(math.ceil((b - a) / h)) + 3 for a, b in bounds)
    g = pv.ImageData(dimensions=(nx, ny, nz), spacing=(h, h, h), origin=(x0 - h, y0 - h, z0 - h))
    p = g.points
    g["d"] = fn(p[:, 0], p[:, 1], p[:, 2]).astype(np.float32)
    m = g.contour([0.0], scalars="d", method="flying_edges").triangulate().clean()
    return m.compute_normals(feature_angle=35, split_vertices=True, auto_orient_normals=True)


def flat_box(bounds):
    """Box with per-face normals (no smoothing across its edges)."""
    return pv.Box(bounds=bounds).triangulate().compute_normals(split_vertices=True, feature_angle=30)


def box_sdf(x, y, z, b):
    (x0, x1), (y0, y1), (z0, z1) = b
    return np.maximum.reduce([x0 - x, x - x1, y0 - y, y - y1, z0 - z, z - z1])


def station_parts(P, angle=180.0, start=0.0, chute_top=None, chute_bottom=None, wall=True, pebble_z=None):
    """Station meshes in mm, origin at the measured pebble centre (+x collimator axis, z chute axis).

    Mirrors openmc_station.build_station: chute (with phi61->phi65 tapers), turntable with counter-bore,
    sealing flange, W collimator with the 3.2 mm throat, Pb chamber, Al end-cap, Ge crystal with pole bore,
    steel can placeholder, queue pebbles at queue_pitch, and a slab of the shared concrete wall.
    Returns a list of (name, mesh, material)."""
    v = P.v
    parts = []
    rb, rc, ro = v("bore_radius"), v("chute_id") / 2, v("chute_outer_radius")
    th, taper = v("turntable_height") / 2, v("taper_length")
    ztop = v("tube_top_z") if chute_top is None else chute_top
    zbot = v("tube_bottom_z") if chute_bottom is None else chute_bottom
    kw = dict(angle=angle, start=start)
    # chute (z axis) ------------------------------------------------------------------------------------
    parts.append(("chute_up", revolve(annulus(rc, ro, th + taper, ztop), "z", **kw), "steel"))
    parts.append(("chute_dn", revolve(annulus(rc, ro, zbot, -th - taper), "z", **kw), "steel"))
    parts.append(("taper_up", revolve([(rb, th), (ro, th), (ro, th + taper), (rc, th + taper)], "z", **kw), "steel"))
    parts.append(("taper_dn", revolve([(rc, -th - taper), (ro, -th - taper), (ro, -th), (rb, -th)], "z", **kw), "steel"))
    # turntable with counter-bore (SDF so the perpendicular pocket is exact up to the grid step) ----------
    xtr, xcb, rcb = v("turntable_radius"), v("beam_steel_outer_x"), v("counterbore_d4") / 2
    half_y = angle <= 180.0 + 1e-6

    def tt(x, y, z):
        r = np.hypot(x, y)
        d = np.maximum.reduce([r - xtr, rb - r, np.abs(z) - th])
        pocket = np.maximum.reduce([np.hypot(y, z) - rcb, xcb - x, x - (xtr + 5)])
        d = np.maximum(d, -pocket)
        if half_y:
            d = np.maximum(d, -y)
        else:
            d = np.maximum(d, -np.maximum(y, -z) if start == 0 else -y)
        return d
    parts.append(("turntable", sdf_mesh(tt, ((-xtr, xtr), (0 if half_y else -xtr, xtr), (-th, th)), 0.6), "steel"))
    # x-axis parts ---------------------------------------------------------------------------------------
    xfb, xce, xt = v("x_flange_back"), v("x_coll_end"), v("x_throat_centre")
    rw, rbo, rthr, thl = v("coll_outer_dia") / 2, v("coll_bore_dia") / 2, v("throat_dia") / 2, v("throat_len") / 2
    parts.append(("flange", revolve(annulus(rbo, v("flange_radius"), xtr, xfb), "x", **kw), "steel"))
    coll = [(rbo, xfb), (rw, xfb), (rw, xce), (rbo, xce), (rbo, xt + thl), (rthr, xt + thl), (rthr, xt - thl),
            (rbo, xt - thl)]
    parts.append(("collimator", revolve(coll, "x", angle=angle, start=start, res=int(angle)), "W"))
    xpf, xcv, xpb = v("x_pb_front"), v("x_cavity_end"), v("x_pb_back")
    rpb, rcav = v("pb_outer_radius"), v("pb_cavity_radius")
    pb = [(rw, xpf), (rpb, xpf), (rpb, xpb), (0.0, xpb), (0.0, xcv), (rcav, xcv), (rcav, xce), (rw, xce)]
    parts.append(("lead", revolve(pb, "x", **kw), "Pb"))
    xcf, xcbk, rcap, cw = v("x_cap_front"), v("x_cap_back"), v("cap_dia") / 2, v("cap_wall")
    cap = [(0.0, xcf), (rcap, xcf), (rcap, xcbk), (0.0, xcbk), (0.0, xcbk - cw), (rcap - cw, xcbk - cw),
           (rcap - cw, xcf + cw), (0.0, xcf + cw)]
    parts.append(("cap", revolve(cap, "x", **kw), "Al"))
    xq0, xq1, rq = v("x_crystal_front"), v("x_crystal_back"), v("crystal_dia") / 2
    rpole, lpole = v("pole_dia") / 2, v("pole_len")
    crys = [(0.0, xq0), (rq, xq0), (rq, xq1), (rpole, xq1), (rpole, xq1 - lpole), (0.0, xq1 - lpole)]
    parts.append(("crystal", revolve(crys, "x", **kw), "Ge"))
    rcan, cwl, xcan = v("can_dia") / 2, v("can_wall"), v("x_can_back")
    can = [(0.0, xcbk), (rcan, xcbk), (rcan, xcan), (0.0, xcan), (0.0, xcan - cwl), (rcan - cwl, xcan - cwl),
           (rcan - cwl, xcbk + cwl), (0.0, xcbk + cwl)]
    parts.append(("can", revolve(can, "x", **kw), "steel"))
    # shared concrete wall slab (thickness from params; the slab's y and z extent is cropped for the view) ---
    if wall:
        xw0, xw1 = xfb, v("bums_x_min")
        ylim, z0, z1 = 2.2 * rpb, -2.0 * rpb, 2.6 * rpb

        def wl(x, y, z):
            d = box_sdf(x, y, z, ((xw0, xw1), (0.0 if half_y else -ylim, ylim), (z0, z1)))
            return np.maximum(d, -(np.hypot(y, z) - rw))
        parts.append(("wall", sdf_mesh(wl, ((xw0, xw1), (0.0 if half_y else -ylim, ylim), (z0, z1)), 4.0), "concrete"))
    # pebbles --------------------------------------------------------------------------------------------
    parts += pebble_parts(P, pebble_z if pebble_z is not None else queue_z(P), angle=angle, start=start,
                          zmin=zbot, zmax=ztop)
    return parts


def queue_z(P):
    pitch = P.v("queue_pitch")
    return [0.0] + [pitch * k for k in range(1, int(P.v("queue_above")) + 1)] + \
           [-pitch * k for k in range(1, int(P.v("queue_below")) + 1)]


def pebble_parts(P, zs, angle=180.0, start=0.0, zmin=-1e9, zmax=1e9, res=None):
    pr, fr = P.v("pebble_radius"), P.v("fuel_zone_radius")
    shell = revolve(sphere_profile(pr, fr), "z", angle=angle, start=start, res=res)
    fuel = revolve(sphere_profile(fr), "z", angle=angle, start=start, res=res)
    out = []
    for k, z in enumerate(zs):
        if z - pr < zmin or z + pr > zmax:
            continue
        out.append((f"pebble_shell_{k}", shell.translate((0, 0, z), inplace=False), "graphite"))
        out.append((f"pebble_fuel_{k}", fuel.translate((0, 0, z), inplace=False), "fuel"))
    return out


# ---------------------------------------------------------------------------------------------------- render
def new_plotter(w, h):
    pl = pv.Plotter(off_screen=True, window_size=(w, h), lighting="none")
    pl.set_background(BG)
    # three-point lighting: warm key, cool fill, rim
    pl.add_light(pv.Light(position=(-1.0, -1.6, 1.4), focal_point=(0, 0, 0), color="#fff6ea", intensity=0.85,
                          light_type="camera light"))
    pl.add_light(pv.Light(position=(1.2, -0.6, 0.3), focal_point=(0, 0, 0), color="#e8f0ff", intensity=0.40,
                          light_type="camera light"))
    pl.add_light(pv.Light(position=(0.2, 1.5, 1.0), focal_point=(0, 0, 0), color="#ffffff", intensity=0.35,
                          light_type="camera light"))
    pl.add_light(pv.Light(light_type="headlight", intensity=0.18))
    return pl


def add_parts(pl, parts, opacity=None):
    for name, m, mat in parts:
        o = (opacity or {}).get(mat, 1.0)
        spec = {"W": 0.45, "Pb": 0.25, "steel": 0.5, "Al": 0.6, "Ge": 0.55, "graphite": 0.15, "fuel": 0.1,
                "concrete": 0.02, "Cu": 0.6, "tally": 0.3}.get(mat, 0.3)
        pl.add_mesh(m, color=COL[mat], smooth_shading=True, specular=spec, specular_power=28, ambient=0.18,
                    diffuse=0.85, opacity=o, name=name)


def project(pl, pts):
    """World points -> image pixel coordinates (x right, y down) of the current render."""
    c = vtk.vtkCoordinate()
    c.SetCoordinateSystemToWorld()
    h = pl.window_size[1]
    out = []
    for p in pts:
        c.SetValue(*map(float, p))
        dx, dy = c.GetComputedDoubleDisplayValue(pl.renderer)
        out.append((dx, h - dy))
    return np.array(out)


def snap(pl):
    pl.render()
    return np.asarray(pl.screenshot(return_img=True))


def compose(img, title, subtitle, labels, footer, out, scale_px=None, dpi=100, note=None):
    """Lay out the render with title, leader-line labels and a source footer; write a 1600 px PNG.

    labels: list of (anchor_xy_px, text_xy_axes_fraction, text, ha)."""
    H, W = img.shape[:2]
    head, foot = 120, 92 + (26 if note else 0)
    fig = plt.figure(figsize=(W / dpi, (H + head + foot) / dpi), dpi=dpi, facecolor=BG)
    ax = fig.add_axes([0, foot / (H + head + foot), 1, H / (H + head + foot)])
    ax.imshow(img, interpolation="lanczos")
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.text(0.025, 1 - 46 / (H + head + foot), title, fontsize=25, fontweight="bold", va="center", color=INK)
    fig.text(0.025, 1 - 88 / (H + head + foot), subtitle, fontsize=14, va="center", color=MUTED)
    for anchor, txt_xy, text, ha in labels:
        ax.annotate(text, xy=anchor, xycoords="data", xytext=(txt_xy[0] * W, txt_xy[1] * H), textcoords="data",
                    fontsize=12.5, ha=ha, va="center", color=INK,
                    bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#c9ced6", lw=0.8, alpha=0.93),
                    arrowprops=dict(arrowstyle="-", color="#3b4048", lw=1.0, shrinkA=0, shrinkB=1.5,
                                    connectionstyle="arc3,rad=0"))
        ax.plot(*anchor, "o", ms=4.2, color="#3b4048", mec="white", mew=0.8)
    if scale_px:
        x0, y0, length_px, text = scale_px
        ax.plot([x0, x0 + length_px], [y0, y0], color=INK, lw=2.5, solid_capstyle="butt")
        for xx in (x0, x0 + length_px):
            ax.plot([xx, xx], [y0 - 7, y0 + 7], color=INK, lw=1.5)
        ax.text(x0 + length_px / 2, y0 - 14, text, ha="center", va="bottom", fontsize=12, color=INK)
    y_f = (foot - 34) / (H + head + foot)
    fig.add_artist(plt.Line2D([0.025, 0.975], [(foot - 10) / (H + head + foot)] * 2, color="#c9ced6", lw=1))
    if note:
        fig.text(0.025, (foot - 30) / (H + head + foot), note, fontsize=12, color=ACCENT, va="center",
                 fontweight="bold")
        y_f = (foot - 62) / (H + head + foot)
    fig.text(0.025, y_f, footer, fontsize=11, color=MUTED, va="center", wrap=True)
    buf = io.BytesIO()
    fig.savefig(buf, dpi=dpi, facecolor=BG, format="png")
    plt.close(fig)
    save_png(Image.open(buf), out)


def save_png(im, out, limit=1.45e6):
    im = im.convert("RGB")
    if im.width != 1600:
        im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    im.save(out, optimize=True)
    if os.path.getsize(out) > limit:
        im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(out, optimize=True)
    print(f"wrote {os.path.relpath(out, REPO)}  {os.path.getsize(out) / 1e6:.2f} MB  {im.size}")


def footer_station(P, extra=""):
    return ("source: hardware_env/station/params.yaml (rev %s, sha256 %s), the same numbers read by openmc_station.py. "
            "[S1]..[S8] published sources (hardware_env/station/refs/SOURCES.md); [ASSUMED] planner placeholders. "
            "Reference geometry assembled from public sources, not an as-built drawing.%s" % (P.rev, P.hash, extra))


def set_cam(pl, focal, direction, dist, up=(0, 0, 1), parallel=None, view_angle=26):
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    pl.camera.focal_point = tuple(focal)
    pl.camera.position = tuple(np.asarray(focal) + dist * d)
    pl.camera.up = up
    pl.camera.view_angle = view_angle
    if parallel:
        pl.camera.enable_parallel_projection()
        pl.camera.parallel_scale = parallel


# ---------------------------------------------------------------------------------------------------- images
W_R, H_R = 1600, 900


def img_station(P):
    v = P.v
    pitch = v("queue_pitch")
    parts = station_parts(P, chute_top=pitch * 2.6, chute_bottom=-pitch * 1.5)
    pl = new_plotter(W_R, H_R)
    pl.enable_anti_aliasing("ssaa")
    add_parts(pl, parts, opacity={"concrete": 0.38})
    set_cam(pl, (450, 0, 70), (-0.33, -1.0, 0.33), 2150, view_angle=28)
    img = snap(pl)
    rpb = v("pb_outer_radius")
    A = project(pl, [
        (0, 0, 2 * pitch),                                    # queue pebble
        (0, 0, 0),                                            # measured pebble
        (-v("turntable_radius") * 0.8, 0, -v("turntable_height") / 2),  # turntable
        ((v("turntable_radius") + v("x_flange_back")) / 2, 0, -v("flange_radius")),
        (v("x_throat_centre"), 0, -v("throat_dia") / 2),      # throat
        (480, 0, -v("coll_outer_dia") / 2),                   # collimator
        ((v("x_flange_back") + v("bums_x_min")) / 2, 1.1 * rpb, 2.6 * rpb),  # wall top face
        (v("x_pb_back") - 30, 0, rpb),                        # Pb
        ((v("x_crystal_front") + v("x_crystal_back")) / 2, 0, v("crystal_dia") / 2),  # crystal
        ((v("x_cap_back") + v("x_can_back")) / 2, 0, -v("can_dia") / 2),  # can
        (-v("chute_outer_radius"), 0, pitch * 1.5),           # chute
    ])
    L = [
        (A[0], (0.04, 0.10), "queued pebbles, pitch " + P.lab("queue_pitch"), "left"),
        (A[10], (0.04, 0.28), "chute " + P.lab("chute_id", "φ{:g}") + ", wall " + P.lab("chute_wall"), "left"),
        (A[1], (0.04, 0.47), "measured pebble, " + P.lab("pebble_dia", "φ{:g}"), "left"),
        (A[2], (0.04, 0.70), "turntable stop, bore " + P.lab("turntable_bore", "φ{:g}"), "left"),
        (A[3], (0.22, 0.95), "sealing flange " + P.lab("flange_thk"), "center"),
        (A[4], (0.44, 0.95), "collimator throat " + P.lab("throat_dia", "φ{:g}"), "center"),
        (A[5], (0.64, 0.86), "W collimator " + P.lab("coll_length"), "center"),
        (A[6], (0.44, 0.04), "shared concrete wall " + P.lab("wall_thk") + " (slab cropped, translucent)", "center"),
        (A[7], (0.96, 0.22), "Pb chamber, wall " + P.lab("pb_wall"), "right"),
        (A[8], (0.62, 0.24), "HPGe crystal " + P.lab("crystal_dia", "φ{:g}"), "center"),
        (A[9], (0.96, 0.80), "steel can (dewar placeholder) [ASSUMED]", "right"),
    ]
    compose(img, "Burnup measurement station, half-section cutaway",
            "Pebble queue in the chute, turntable stop, W collimator through the shared wall, Pb chamber and HPGe "
            "detector. Section plane y = 0 through the collimator axis.",
            L, footer_station(P), os.path.join(OUT, "3d_station_cutaway.png"))
    pl.close()


def img_detector(P):
    v = P.v
    parts = [p for p in station_parts(P, wall=False, chute_top=v("queue_pitch") * 0.6,
                                      chute_bottom=-v("queue_pitch") * 0.6)]
    pl = new_plotter(W_R, H_R)
    pl.enable_anti_aliasing("ssaa")
    add_parts(pl, parts)
    xc = (v("x_pb_front") + v("x_pb_back")) / 2
    set_cam(pl, (xc - 20, 0, 0), (-0.30, -1.0, 0.40), 900, view_angle=28)
    img = snap(pl)
    xq = (v("x_crystal_front") + v("x_crystal_back")) / 2
    A = project(pl, [
        (v("x_crystal_front") + 6, 0, v("crystal_dia") / 2 * 0.55),
        (v("x_crystal_back") - v("pole_len") / 2, 0, 0),
        (v("x_cap_front"), 0, -v("cap_dia") / 2 + 4),
        (v("x_pb_front") + 30, 0, v("pb_outer_radius") - 10),
        (v("x_cavity_end") - 40, 0, -v("pb_cavity_radius")),
        (v("x_coll_end") - 40, 0, -v("coll_outer_dia") / 2 + 10),
        (v("x_can_back") - 50, 0, v("can_dia") / 2),
        (v("x_coll_end") - 5, 0, v("coll_bore_dia") / 2),
        (v("x_pb_back") - 30, 0, -v("pb_outer_radius") + 20),
    ])
    L = [
        (A[0], (0.33, 0.10), "Ge crystal " + P.lab("crystal_dia", "φ{:g}") + " x " + P.lab("crystal_len"), "center"),
        (A[1], (0.62, 0.10), "pole bore " + P.lab("pole_dia", "φ{:g}") + " x " + P.lab("pole_len") + " (void)", "center"),
        (A[2], (0.30, 0.88), "Al end-cap " + P.lab("cap_dia", "φ{:g}") + ", wall " + P.lab("cap_wall"), "center"),
        (A[3], (0.12, 0.20), "Pb front plate, " + P.lab("pb_wall"), "left"),
        (A[4], (0.55, 0.92), "Pb cavity R " + P.lab("pb_cavity_radius") + ", length " + P.lab("pb_cavity_len"), "center"),
        (A[5], (0.10, 0.70), "W collimator exit, bore " + P.lab("coll_bore_dia", "φ{:g}"), "left"),
        (A[6], (0.90, 0.16), "steel can " + P.lab("can_dia", "φ{:g}"), "right"),
        (A[8], (0.92, 0.82), "Pb outer R " + P.lab("pb_outer_radius"), "right"),
    ]
    compose(img, "HPGe detector in its lead chamber",
            "Pebble centre to crystal centre %g mm [%s], derived from the S1/S2 component stack "
            "(S2 prints %g mm: conflict C3)." % (v("source_detector"), P.t("source_detector"),
                                                v("source_detector_printed")),
            L, footer_station(P), os.path.join(OUT, "3d_detector_closeup.png"))
    pl.close()


def img_stop(P):
    v = P.v
    pitch = v("queue_pitch")
    parts = station_parts(P, wall=False, chute_top=pitch * 0.55, chute_bottom=-pitch * 0.55)
    parts = [p for p in parts if p[0] not in ("lead", "cap", "crystal", "can")]
    pl = new_plotter(W_R, H_R)
    pl.enable_anti_aliasing("ssaa")
    add_parts(pl, parts)
    set_cam(pl, (55, 0, 0), (-0.55, -1.0, 0.45), 560, view_angle=28)
    img = snap(pl)
    A = project(pl, [
        (-(v("pebble_radius") + v("fuel_zone_radius")) / 2 * 0.7, 0,
         (v("pebble_radius") + v("fuel_zone_radius")) / 2 * 0.7),  # shell ring
        (0, 0, -v("fuel_zone_radius") * 0.4),                     # fuel zone
        ((v("bore_radius") + v("beam_steel_outer_x")) / 2, 0, -12),  # d2 steel web
        ((v("beam_steel_outer_x") + v("turntable_radius")) / 2, 0, -v("counterbore_d4") / 2),  # counterbore
        ((v("turntable_radius") + v("x_flange_back")) / 2, 0, v("flange_radius") - 8),
        (v("x_flange_back") + 60, 0, v("coll_bore_dia") / 2),
        (v("x_flange_back") + 60, 0, v("coll_outer_dia") / 2),
        (0, v("chute_outer_radius") * 0.8, v("turntable_height") / 2 + v("taper_length") / 2),
        (-v("turntable_radius") * 0.7, 0, -v("turntable_height") / 2),
    ])
    L = [
        (A[0], (0.03, 0.36), "graphite shell, pebble " + P.lab("pebble_dia", "φ{:g}"), "left"),
        (A[1], (0.03, 0.74), "fuel zone " + P.lab("fuel_zone_dia", "φ{:g}"), "left"),
        (A[2], (0.62, 0.08), "steel in beam path d2 " + P.lab("beam_steel_d2"), "center"),
        (A[3], (0.50, 0.93), "counter-bore d4 " + P.lab("counterbore_d4", "φ{:g}") + ", depth " + P.lab("counterbore_depth"), "center"),
        (A[4], (0.96, 0.22), "sealing flange " + P.lab("flange_thk"), "right"),
        (A[5], (0.96, 0.40), "collimator bore " + P.lab("coll_bore_dia", "φ{:g}"), "right"),
        (A[6], (0.96, 0.80), "W collimator " + P.lab("coll_outer_dia", "φ{:g}"), "right"),
        (A[7], (0.03, 0.12), "taper φ%g to φ%g over %s" % (v("turntable_bore"), v("chute_id"), P.lab("taper_length")), "left"),
        (A[8], (0.03, 0.92), "turntable " + P.lab("turntable_height") + " thick", "left"),
    ]
    compose(img, "Pebble at the measurement stop",
            "Turntable bore, collimating counter-bore and the 15 mm steel the gamma rays cross before the W "
            "collimator. Pebble centre aligned to %s." % P.lab("align_tol", "±{:g}"),
            L, footer_station(P), os.path.join(OUT, "3d_pebble_stop.png"))
    pl.close()


def img_pebble(P):
    v = P.v
    pr, fr = v("pebble_radius"), v("fuel_zone_radius")
    def hemi(r_out, r_in, upper):
        t = np.linspace(0, np.pi / 2, 48) * (1 if upper else -1)
        prof = [(r_out * np.cos(a), r_out * np.sin(a)) for a in t]
        prof += [(r_in * np.cos(a), r_in * np.sin(a)) for a in t[::-1]] if r_in > 0 else [(0.0, 0.0)]
        return prof
    # octant cutaway: upper half swept 270 deg (missing octant x > 0, y < 0, z > 0), lower half full
    meshes = [("shell_u", revolve(hemi(pr, fr, True), "z", angle=270, res=180), "graphite"),
              ("shell_l", revolve(hemi(pr, fr, False), "z", angle=360, res=240), "graphite"),
              ("fuel_u", revolve(hemi(fr, 0, True), "z", angle=270, res=180), "fuel"),
              ("fuel_l", revolve(hemi(fr, 0, False), "z", angle=360, res=240), "fuel")]
    pl = new_plotter(1200, 900)
    pl.enable_anti_aliasing("ssaa")
    add_parts(pl, meshes)
    set_cam(pl, (0, 0, -2), (0.9, -1.0, 0.75), 205, view_angle=26)
    img = snap(pl)
    rm = (pr + fr) / 2
    A = project(pl, [(rm * 0.7, -rm * 0.7, 0), (fr * 0.45, -fr * 0.45, 0), (-pr * 0.5, -pr * 0.6, -pr * 0.62),
                     (0, -fr * 0.55, fr * 0.6)])
    # place render in a 1600 wide canvas with a side panel of facts
    canvas = np.full((900, 1600, 3), np.array(matplotlib.colors.to_rgb(BG)) * 255, np.uint8)
    canvas[:, 0:1200] = img[:, :, :3]
    A[2] = project(pl, [(pr * 0.35, -pr * 0.75, -pr * 0.56)])[0]
    L = [
        (A[0], (0.88, 0.62), "graphite shell\n" + "%g mm thick (derived)" % (pr - fr), "center"),
        (A[2], (0.12, 0.86), "outer " + P.lab("pebble_dia", "φ{:g}"), "left"),
        (A[3], (0.10, 0.14), "fuel zone " + P.lab("fuel_zone_dia", "φ{:g}"), "left"),
    ]
    side = ("What the repository models\n\n"
            "• graphite sphere %s\n"
            "• fuel zone %s\n"
            "• OpenMC fills both zones with\n   graphite; U and fission-product\n"
            "   mass are neglected (params.yaml)\n"
            "• the gamma source is sampled\n   uniformly in the fuel zone\n   (hardware_env/th1a/REPORT.md)\n\n"
            "Not modelled here\n\n"
            "• TRISO coated particles (kernel,\n   buffer, PyC and SiC layers) are\n"
            "   not resolved anywhere in this\n   repository, so none are drawn."
            % (P.lab("pebble_dia", "φ{:g}"), P.lab("fuel_zone_dia", "φ{:g}")))
    compose_side(canvas, "Fuel pebble, octant cutaway", "Two-zone pebble exactly as the station and dose models build it.",
                 L, side, footer_station(P), os.path.join(OUT, "3d_pebble.png"))
    pl.close()


def compose_side(img, title, subtitle, labels, side, footer, out, dpi=100):
    H, W = img.shape[:2]
    head, foot = 120, 92
    tot = H + head + foot
    fig = plt.figure(figsize=(W / dpi, tot / dpi), dpi=dpi, facecolor=BG)
    ax = fig.add_axes([0, foot / tot, 1, H / tot])
    ax.imshow(img)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.text(0.025, 1 - 46 / tot, title, fontsize=25, fontweight="bold", va="center")
    fig.text(0.025, 1 - 88 / tot, subtitle, fontsize=14, va="center", color=MUTED)
    for anchor, txt_xy, text, ha in labels:
        ax.annotate(text, xy=anchor, xytext=(txt_xy[0] * 1200, txt_xy[1] * H), fontsize=13, ha=ha, va="center",
                    bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#c9ced6", lw=0.8, alpha=0.93),
                    arrowprops=dict(arrowstyle="-", color="#3b4048", lw=1.0, shrinkA=0, shrinkB=1.5))
        ax.plot(*anchor, "o", ms=4.2, color="#3b4048", mec="white", mew=0.8)
    ax.text(1205, 90, side, fontsize=12.5, va="top", ha="left", color=INK, linespacing=1.45,
            bbox=dict(boxstyle="round,pad=0.8", fc="white", ec="#c9ced6", lw=0.8))
    fig.add_artist(plt.Line2D([0.025, 0.975], [(foot - 10) / tot] * 2, color="#c9ced6", lw=1))
    fig.text(0.025, (foot - 34) / tot, footer, fontsize=11, color=MUTED, va="center", wrap=True)
    buf = io.BytesIO()
    fig.savefig(buf, dpi=dpi, facecolor=BG, format="png")
    plt.close(fig)
    save_png(Image.open(buf), out)


def img_building(P):
    v = P.v
    bx0, bx1, hy = v("eq_x_outer"), v("bums_x_outer"), v("building_half_y")
    ry = v("room_y") / 2
    fz, cz, bz0 = v("floor_z"), v("ceiling_z"), v("floor_bottom_z")
    xfb, bmin, eqmin, bmax = v("x_flange_back"), v("bums_x_min"), v("eq_x_min"), v("bums_x_max")
    # concrete as boxes; front half (y < 0) and roof removed so the rooms are visible
    boxes = [((bx0, bx1), (0, hy), (bz0, fz)),           # floor slab
             ((bx0, bx1), (ry, hy), (fz, cz)),           # back wall
             ((bx0, eqmin), (0, ry), (fz, cz)),          # equipment-room outer wall
             ((xfb, bmin), (0, ry), (fz, cz)),           # shared wall
             ((bmax, bx1), (0, ry), (fz, cz))]           # BUMS-room outer wall
    parts = []
    for i, ((a, b), (c, d), (e, f)) in enumerate(boxes):
        parts.append((f"concrete_{i}", flat_box((a, b, c, d, e, f)), "concrete"))
    st = station_parts(P, wall=False)
    parts += st
    cab = v("cabinet_size") / 2
    for nm, x in (("cab_eq", -v("p4_distance")), ("cab_b", v("p4b_distance"))):
        parts.append((nm, flat_box((x - cab, x + cab, 0, cab, -cab, cab)), "steel"))
    tal = {"P1": (v("p1_x"), v("p1_y"), 0.0), "P2": (-v("p2_radial_offset"), 0.0, v("p2_along_chute")),
           "P3": (v("p3_x"), 0.0, 0.0), "P4": (-v("p4_distance"), 0.0, 0.0), "P4b": (v("p4b_distance"), 0.0, 0.0),
           "P5": (v("p5_distance"), 0.0, 0.0)}
    for k, c in tal.items():
        parts.append((f"tally_{k}", pv.Sphere(radius=v("tally_radius") * 2.2, center=c, theta_resolution=48,
                                              phi_resolution=48), "tally"))
    pl = new_plotter(W_R, H_R)
    pl.enable_anti_aliasing("ssaa")
    add_parts(pl, parts, opacity={"tally": 0.85})
    set_cam(pl, (230, 600, 300), (-0.25, -1.0, 0.95), 15500, view_angle=30)
    img = snap(pl)
    A = project(pl, [(-2100, ry, cz * 0.6), (2400, ry, cz * 0.6), ((xfb + bmin) / 2, ry * 0.4, cz),
                     tal["P1"], tal["P2"], tal["P3"], tal["P4"], tal["P4b"], tal["P5"], (500, 0, 0),
                     (bx1 - 150, ry * 0.4, cz)])
    L = [
        (A[2], (0.47, 0.06), "shared wall %s, seal-flange boundary" % P.lab("wall_thk"), "center"),
        (A[9], (0.36, 0.91), "station (chute, collimator, Pb chamber, HPGe)", "center"),
        (A[3], (0.52, 0.80), "P1", "center"), (A[4], (0.42, 0.30), "P2", "center"),
        (A[5], (0.75, 0.76), "P3", "center"), (A[6], (0.22, 0.75), "P4 (cabinet)", "center"),
        (A[7], (0.64, 0.88), "P4b (cabinet)", "center"), (A[8], (0.93, 0.62), "P5 (outside)", "center"),
    ]
    fig_note = None
    compose(img, "Station in its rooms: dose-tally layout",
            "Equipment room (left) and BUMS room (right), roof and front half removed. Red spheres: tally points "
            "P1 to P5 of the OpenMC model (enlarged x2.2 for visibility).",
            L + [(A[0], (0.21, 0.20), "equipment room %s x %s" % (P.lab("room_x"), P.lab("room_y")), "center"),
                 (A[1], (0.82, 0.22), "BUMS room, height " + P.lab("room_z"), "center")],
            footer_station(P, " All room, wall and tally dimensions are ASSUMED (replace by civil drawing)."),
            os.path.join(OUT, "3d_building.png"), note=fig_note)
    pl.close()


# ---------------------------------------------------------------------------------------------------- bed
def illustrative_packing(B, seed=7, iters=320):
    """Random packing of N spheres in the dem/bed.py vessel by gravity + overlap relaxation.

    Not a DEM result. It only fills the vessel at a plausible packing so the vessel and pebble size read
    correctly; no contact mechanics, no friction, no flow."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    R, rc, cone, rad, fuzz = B["R"], B["r_chute"], math.radians(B["cone"]), B["rad"], B["fuzz"]
    N = B["N"]
    zc = (R - rc) / math.tan(cone)
    r = rad * (1 + rng.uniform(-fuzz, fuzz, N))
    # start: jittered simple-cubic lattice (spacing 2.1 r) inside the vessel, filled from the bottom up
    a = 2.1 * rad
    g1 = np.arange(-R, R + a, a)
    zz = np.arange(rad, 4.0, a)
    X, Y, Z = np.meshgrid(g1, g1, zz, indexing="ij")
    q = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    rq = np.hypot(q[:, 0], q[:, 1])
    inside = np.where(q[:, 2] >= zc, rq <= R - 1.2 * rad, rq <= rc + q[:, 2] * math.tan(cone) - 1.3 * rad)
    q = q[inside]
    q = q[np.argsort(q[:, 2] + rng.uniform(0, 1e-6, len(q)), kind="stable")][:N]
    p = q + rng.uniform(-0.45, 0.45, q.shape) * rad
    cs, sn = math.cos(cone), math.sin(cone)
    for it in range(iters):
        g = 0.12 * rad if it < iters - 40 else 0.03 * rad
        p[:, 2] -= g
        if it < iters - 60:                       # decaying random kicks break up the start lattice
            p += rng.normal(0.0, 0.12 * rad * (1 - it / (iters - 60)), p.shape)
        for _ in range(3):
            tree = cKDTree(p)
            pairs = tree.query_pairs(2.0 * rad * (1 + fuzz), output_type="ndarray")
            if len(pairs):
                i, j = pairs[:, 0], pairs[:, 1]
                d = p[j] - p[i]
                dist = np.linalg.norm(d, axis=1)
                ov = r[i] + r[j] - dist
                m = ov > 0
                i, j, d, dist, ov = i[m], j[m], d[m], dist[m], ov[m]
                n = d / np.maximum(dist, 1e-9)[:, None]
                corr = 0.5 * ov[:, None] * n
                np.add.at(p, i, -corr)
                np.add.at(p, j, corr)
            # walls: cylinder above the cone, cone below, plug at z = 0
            rxy = np.hypot(p[:, 0], p[:, 1])
            ex = rxy - (R - r)
            m = (p[:, 2] >= zc) & (ex > 0)
            p[m, :2] *= ((R - r[m]) / rxy[m])[:, None]
            rxy = np.hypot(p[:, 0], p[:, 1])
            dcone = (rxy - (rc + p[:, 2] * math.tan(cone))) * cs + r
            m = (p[:, 2] < zc) & (dcone > 0)
            if m.any():
                ur = p[m, :2] / np.maximum(rxy[m], 1e-9)[:, None]
                p[m, :2] -= ur * (dcone[m] * cs)[:, None]
                p[m, 2] += dcone[m] * sn
            p[:, 2] = np.maximum(p[:, 2], r)
    return p, r, zc


def img_bed(P):
    B = bed_constants()
    p, r, zc = illustrative_packing(B)
    s = 1000.0                                    # m -> mm for rendering
    keep = p[:, 1] > -0.2 * B["rad"]              # cut the bed at y = 0 to show the inside
    pts = pv.PolyData(p[keep] * s)
    pts["r"] = r[keep] * s
    # subtle height shading so the packing reads; colour is NOT a data field
    pts["shade"] = 0.85 + 0.15 * np.random.default_rng(3).random(keep.sum())
    glyph = pts.glyph(geom=pv.Sphere(radius=1.0, theta_resolution=18, phi_resolution=12), scale="r", orient=False)
    top = float(np.percentile(p[:, 2], 99.5)) + 2 * B["rad"]
    R, rc = B["R"] * s, B["r_chute"] * s
    zcs = zc * s
    wall_top = top * s + 60
    vessel = revolve([(R, zcs), (R + 6, zcs), (R + 6, wall_top), (R, wall_top)], "z", angle=180, res=120)
    conem = revolve([(rc, 0), (rc + 6, 0), (R + 6, zcs), (R, zcs)], "z", angle=180, res=120)
    pl = new_plotter(1200, 1000)
    pl.enable_anti_aliasing("ssaa")
    pl.add_mesh(glyph, scalars="shade", cmap=["#454545", "#5c5c5c"], show_scalar_bar=False, smooth_shading=True,
                specular=0.25, specular_power=20, ambient=0.2)
    pl.add_mesh(vessel, color=COL["steel"], opacity=0.55, smooth_shading=True, specular=0.4)
    pl.add_mesh(conem, color=COL["steel"], opacity=0.55, smooth_shading=True, specular=0.4)
    exit_z = B["chute_z"] * s
    pl.add_mesh(pv.Disc(center=(0, 0, exit_z), inner=0, outer=rc, normal=(0, 0, 1), c_res=64), color=ACCENT,
                opacity=0.5)
    lt = B["r_load"] * s
    pl.add_mesh(revolve(annulus(lt, lt + 4, wall_top - 40, wall_top + 140), "z", angle=180, res=60),
                color=ACCENT, opacity=0.6, smooth_shading=True)
    set_cam(pl, (0, 0, (exit_z + wall_top + 140) / 2), (0.0, -1.0, 0.30), 3900, view_angle=30)
    img = snap(pl)
    A = project(pl, [(-R, 0, (zcs + wall_top) / 2), (-(rc + R) / 2, 0, zcs / 2), (0, 0, exit_z),
                     (-lt, 0, wall_top + 100), (R * 0.3, 0, zcs + 120)])
    canvas = np.full((1000, 1600, 3), np.array(matplotlib.colors.to_rgb(BG)) * 255, np.uint8)
    canvas[:, 0:1200] = img[:, :, :3]
    L = [
        (A[0], (0.10, 0.22), "cylinder R = %g m" % B["R"], "left"),
        (A[1], (0.10, 0.70), "cone, %g° half-angle" % B["cone"], "left"),
        (A[2], (0.62, 0.94), "exit plane z = %g m,\norifice radius %g m" % (B["chute_z"], B["r_chute"]), "center"),
        (A[3], (0.75, 0.06), "central loading tube r = %g m\n(height schematic)" % B["r_load"], "center"),
    ]
    side = ("Vessel from dem/bed.py\n\n"
            "• R = %g m, cone half-angle %g°\n• orifice radius %g m\n"
            "• pebble r = %g m ±%g %%\n• N = %d (T7.1 measured run,\n   results/T7.1.json)\n\n"
            "Packing is illustrative\n\n"
            "No pebble positions are stored in\nthis repository. The spheres here\n"
            "are a random packing made by\ntools/render_3d.py (gravity plus\noverlap relaxation), NOT a DEM\n"
            "snapshot. Shading is cosmetic.\n\nT7.1 outcome: the 10k run jammed\nafter about one pass."
            % (B["R"], B["cone"], B["r_chute"], B["rad"], B["fuzz"] * 100, B["N"]))
    H = 1000
    head, foot = 120, 92
    tot = H + head + foot
    fig = plt.figure(figsize=(16, tot / 100), dpi=100, facecolor=BG)
    ax = fig.add_axes([0, foot / tot, 1, H / tot])
    ax.imshow(canvas)
    ax.set_xlim(0, 1600)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.text(0.025, 1 - 46 / tot, "Recirculating pebble bed (DEM vessel)", fontsize=25, fontweight="bold", va="center")
    fig.text(0.025, 1 - 88 / tot, "Half-section of the YADE bed geometry used for T7.1 pebble-flow timing.",
             fontsize=14, va="center", color=MUTED)
    for anchor, (tx, ty), text, ha in L:
        ax.annotate(text, xy=anchor, xytext=(tx * 1200, ty * H), fontsize=13, ha=ha, va="center",
                    bbox=dict(boxstyle="round,pad=0.32", fc="white", ec="#c9ced6", lw=0.8, alpha=0.93),
                    arrowprops=dict(arrowstyle="-", color="#3b4048", lw=1.0, shrinkA=0, shrinkB=1.5))
        ax.plot(*anchor, "o", ms=4.2, color="#3b4048", mec="white", mew=0.8)
    ax.text(1215, 60, side, fontsize=13, va="top", ha="left", linespacing=1.4,
            bbox=dict(boxstyle="round,pad=0.8", fc="white", ec="#c9ced6", lw=0.8))
    ax.text(1375, 900, "SCHEMATIC PACKING,\nNOT DEM OUTPUT", ha="center", va="center", fontsize=14,
            fontweight="bold", color=ACCENT)
    fig.add_artist(plt.Line2D([0.025, 0.975], [(foot - 10) / tot] * 2, color="#c9ced6", lw=1))
    fig.text(0.025, (foot - 34) / tot, "source: dem/bed.py (vessel constants R, CONE_DEG, R_CHUTE, RAD, FUZZ, CHUTE_Z, "
             "R_LOAD), results/T7.1.json (N). Wall drawn to the fill level; loading-tube height and all pebble positions are schematic.",
             fontsize=11, color=MUTED, va="center")
    buf = io.BytesIO()
    fig.savefig(buf, dpi=100, facecolor=BG, format="png")
    plt.close(fig)
    save_png(Image.open(buf), os.path.join(OUT, "3d_pebble_bed.png"))
    pl.close()


# ---------------------------------------------------------------------------------------------------- GIFs
def save_gif(frames, out, fps, limit=3.9e6):
    """Frames (list of RGB arrays) -> palette GIF; shrinks the palette if the file is too large."""
    for colors in (256, 192, 128, 96):
        pick = [frames[int(i)] for i in np.linspace(0, len(frames) - 1, 6)]
        # material colours are rare in pixel count (the crystal is tiny): add swatches of their shades so
        # median-cut keeps them instead of mapping yellow Ge to the red accent
        sw = np.concatenate([np.full((40, pick[0].shape[1] // len(COL) + 1, 3), np.array(matplotlib.colors.to_rgb(c))
                                     * 255 * k, np.uint8) for c in COL.values() for k in (0.55, 0.8, 1.0)], axis=1)
        sw = np.vstack([sw[:, i * pick[0].shape[1]:(i + 1) * pick[0].shape[1]] for i in range(3)])
        pal = Image.fromarray(np.vstack(pick + [sw])).quantize(colors=colors, method=Image.Quantize.MEDIANCUT)
        ims = [Image.fromarray(f).quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for f in frames]
        ims[0].save(out, save_all=True, append_images=ims[1:], duration=int(1000 / fps), loop=0, optimize=True,
                    disposal=1)
        if os.path.getsize(out) <= limit:
            break
    print(f"wrote {os.path.relpath(out, REPO)}  {os.path.getsize(out) / 1e6:.2f} MB  {len(frames)} frames")


def caption_bar(frame, title, foot, w=None):
    h, w0 = frame.shape[:2]
    fig = plt.figure(figsize=(w0 / 100, (h + 90) / 100), dpi=100, facecolor=BG)
    ax = fig.add_axes([0, 40 / (h + 90), 1, h / (h + 90)])
    ax.imshow(frame)
    ax.axis("off")
    fig.text(0.02, 1 - 25 / (h + 90), title, fontsize=15, fontweight="bold", va="center")
    fig.text(0.02, 20 / (h + 90), foot, fontsize=9.5, color=MUTED, va="center")
    fig.canvas.draw()
    a = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    plt.close(fig)
    return a


def anim_orbit(P):
    v = P.v
    parts = station_parts(P, angle=270, start=-90, wall=False, chute_top=v("queue_pitch") * 2.6,
                          chute_bottom=-v("queue_pitch") * 1.6)
    pl = new_plotter(760, 470)
    pl.enable_anti_aliasing("ssaa")
    add_parts(pl, parts)
    focal = (430, 0, 60)
    frames = []
    n = 60
    for k in range(n):
        a = 2 * np.pi * k / n
        d = (-0.45 * math.cos(a) + 0.9 * math.sin(a) * 0, -math.cos(a), 0.42)
        d = (math.sin(a) * 1.0 - 0.3, -math.cos(a), 0.42)
        set_cam(pl, focal, d, 2700, view_angle=30)
        frames.append(caption_bar(snap(pl)[:, :, :3], "Measurement station, three-quarter cutaway",
                                  "source: hardware_env/station/params.yaml rev %s (sha256 %s); S1..S8 + ASSUMED tags "
                                  "as in the stills" % (P.rev, P.hash)))
    pl.close()
    save_gif(frames, os.path.join(OUT, "anim_station_orbit.gif"), fps=15)


def anim_measure(P):
    import h5py
    v = P.v
    with h5py.File(SPECTRA, "r") as f:
        b = f["burnup_true"][:]
        row = int(np.argmin(np.abs(b - np.median(b))))   # the pebble with median burnup in the toy set
        counts = f["counts_hpge"][row].astype(np.int64)
        count_s = float(f["count_s"][row])
        burn = float(b[row])
        cool = float(f["cooling_h"][row])
        nbins = counts.size
    E = (np.arange(nbins) + 0.5) * 2000.0 / nbins
    rng = np.random.default_rng(11)
    pitch = v("queue_pitch")
    # static parts (no pebbles), pebbles added per frame
    stat = [p for p in station_parts(P, angle=180, wall=False, chute_top=pitch * 2.6, chute_bottom=-pitch * 1.6,
                                     pebble_z=[])]
    pl = new_plotter(620, 520)
    pl.enable_anti_aliasing("ssaa")
    add_parts(pl, stat)
    zq = np.array(queue_z(P))
    n_move, n_count, n_hold = 16, 40, 10
    frames = []
    # thinning fractions: a binomial sub-sample of a Poisson spectrum is the spectrum at an earlier time
    fr = np.linspace(0, 1, n_count + 1)[1:]
    partial = np.zeros_like(counts)
    snaps_c = []
    rem = counts.copy()
    prev = 0.0
    for f in fr:
        q = (f - prev) / (1 - prev) if prev < 1 else 1.0
        add = rng.binomial(rem, min(q, 1.0))
        partial = partial + add
        rem = rem - add
        prev = f
        snaps_c.append(partial.copy())
    peak = (E > 655) & (E < 668)
    total = 0
    steps = [("move", k) for k in range(n_move)] + [("count", k) for k in range(n_count)] + \
            [("hold", k) for k in range(n_hold)]
    for phase, k in steps:
        off = pitch * (1 - (k + 1) / n_move) if phase == "move" else 0.0
        off = pitch * 0.5 * (1 + math.cos(math.pi * (k + 1) / n_move)) if phase == "move" else 0.0
        for nm in list(pl.actors):
            if nm.startswith("pebble_"):
                pl.remove_actor(nm)
        pp = pebble_parts(P, list(zq + off), angle=180, zmin=-pitch * 1.6, zmax=pitch * 2.6, res=60)
        add_parts(pl, pp)
        set_cam(pl, (300, 0, 120), (-0.35, -1.0, 0.30), 2100, view_angle=30)
        img3d = snap(pl)[:, :, :3]
        if phase == "move":
            c = np.zeros_like(counts)
            t_s = 0.0
        elif phase == "count":
            c = snaps_c[k]
            t_s = count_s * fr[k]
        else:
            c = counts
            t_s = count_s
        frames.append(measure_frame(img3d, E, c, counts, t_s, count_s, burn, cool, row, phase, peak, P))
    pl.close()
    save_gif(frames, os.path.join(OUT, "anim_pebble_measurement.gif"), fps=10)


def measure_frame(img3d, E, c, full, t_s, count_s, burn, cool, row, phase, peak, P):
    fig = plt.figure(figsize=(12.0, 6.4), dpi=100, facecolor=BG)
    ax0 = fig.add_axes([0.0, 0.10, 0.50, 0.80])
    ax0.imshow(img3d)
    ax0.axis("off")
    ax = fig.add_axes([0.575, 0.20, 0.40, 0.62], facecolor="white")
    ymax = full.max() * 2.0
    ax.fill_between(E, np.maximum(c, 0.8), 0.8, step="mid", color="#4c78a8", alpha=0.35, lw=0)
    ax.step(E, np.maximum(c, 0.8), where="mid", color="#2f5d8a", lw=0.8)
    ax.set_yscale("log")
    ax.set_ylim(0.8, ymax)
    ax.set_xlim(0, 2000)
    ax.set_xlabel("energy (keV)", fontsize=11)
    ax.set_ylabel("counts per bin", fontsize=11)
    ax.tick_params(labelsize=9)
    for s in ax.spines.values():
        s.set_color("#c9ced6")
    ax.axvspan(655, 668, color=ACCENT, alpha=0.18, lw=0)
    ax.text(675, ymax / 1.6, "Cs-137\n662 keV", fontsize=9, color=ACCENT, va="top")
    npk = int(c[peak].sum())
    state = {"move": "queue advances %g mm" % P.v("queue_pitch"),
             "count": "counting", "hold": "count complete"}[phase]
    fig.text(0.575, 0.885, "HPGe spectrum, %s" % state, fontsize=13, fontweight="bold", va="center")
    fig.text(0.575, 0.845, "t = %5.1f s of %g s    counts in 655-668 keV: %d" % (t_s, count_s, npk), fontsize=11,
             va="center", family="DejaVu Sans Mono", color=INK)
    fig.text(0.02, 0.945, "One pebble at the measurement station", fontsize=17, fontweight="bold", va="center")
    fig.text(0.02, 0.075, "geometry: hardware_env/station/params.yaml rev %s (sha256 %s), queue pitch %s." % (
             P.rev, P.hash, P.lab("queue_pitch")), fontsize=8.6, color=MUTED, va="center")
    fig.text(0.02, 0.048, "spectrum: measurement/spectra_toy.h5 row %d (toy simulation, %.1f GWd/tHM, %.0f h "
             "cooling); partial spectra by binomial thinning of the stored counts." % (row, burn, cool),
             fontsize=8.6, color=MUTED, va="center")
    fig.text(0.02, 0.022, "Motion and count-up speed are schematic (not to time scale). The count time is the file's "
             "count_s.", fontsize=8.6, color=ACCENT, va="center")
    fig.canvas.draw()
    a = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    plt.close(fig)
    return a


TARGETS = {"station": img_station, "detector": img_detector, "stop": img_stop, "pebble": img_pebble,
           "building": img_building, "bed": img_bed, "orbit": anim_orbit, "measure": anim_measure}


def main(argv):
    os.makedirs(OUT, exist_ok=True)
    P = Params()
    names = argv or list(TARGETS)
    for n in names:
        TARGETS[n](P)


if __name__ == "__main__":
    main(sys.argv[1:])
