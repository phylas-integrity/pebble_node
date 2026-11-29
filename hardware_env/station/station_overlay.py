"""Overlay the drawing outline (red) on the OpenMC geometry plots at the same scale, and score solid/air agreement.
Inputs: xml/station/xz_viewA.png (1 mm/px) and xy_viewB.png (5 mm/px) made by openmc_station.py --plots.
Outputs: overlay_viewA.png, overlay_viewB.png, overlay_report.json
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import station_drawing as sd
from station_params import Params

P = Params(); v = P.v
SPECS = {
    "A": ("xz_viewA.png", (-200, 1100), (-650, 1400), 1.0),
    "B": ("xy_viewB.png", (v("eq_x_outer") - 200, v("bums_x_outer") + 200), (-v("building_half_y") - 200, v("building_half_y") + 200), 5.0),
}


def mk(w_px, h_px, xr, yr, dpi=100):
    fig = plt.figure(figsize=(w_px / dpi, h_px / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(*xr); ax.set_ylim(*yr); ax.axis("off")
    V = sd.View.__new__(sd.View); V.ax = ax; V.s = 1.0; V.xlim = xr; V.ylim = yr
    return fig, V


rep = {}
for k, (fn, xr, yr, res) in SPECS.items():
    im = np.array(Image.open(os.path.join(HERE, "xml", "station", fn)).convert("RGB"))
    h, w = im.shape[:2]
    draw = sd.draw_elevation if k == "A" else sd.draw_plan
    kw = {"show_extras": False} if k == "A" else {}
    # overlay picture
    fig, V = mk(w, h, xr, yr)
    V.ax.imshow(im, extent=(xr[0], xr[1], yr[0], yr[1]), origin="upper", zorder=0, interpolation="nearest")
    sd.LW = 0.5
    draw(V, P, fill=False, **kw)
    for p in list(V.ax.patches):
        p.set_edgecolor("red")
    fig.savefig(os.path.join(HERE, f"overlay_view{k}.png"), dpi=100)
    plt.close(fig)
    # mask agreement
    dom = tuple(np.unique(im.reshape(-1, 3), axis=0, return_counts=True)[0][np.argmax(np.unique(im.reshape(-1, 3), axis=0, return_counts=True)[1])])
    omc_solid = ~((im == np.array(dom)).all(-1) | (im == 255).all(-1))
    saved = dict(sd.COL)
    for kk in sd.COL: sd.COL[kk] = "#000000"
    sd.COL["air"] = "#ffffff"
    sd.LW = 0.0
    fig, V = mk(w, h, xr, yr)
    draw(V, P, fill=True, hatch=False, **kw)
    fig.canvas.draw()
    dr = np.asarray(fig.canvas.buffer_rgba())[..., :3]
    plt.close(fig)
    sd.COL.update(saved)
    dr_solid = (dr.sum(-1) < 384)
    agree = float((dr_solid == omc_solid).mean())
    # mismatch ignoring a 2 px band around edges
    from scipy.ndimage import binary_dilation
    edge = binary_dilation(omc_solid ^ binary_dilation(omc_solid), iterations=2) | binary_dilation(dr_solid ^ binary_dilation(dr_solid), iterations=2)
    inner = float(((dr_solid == omc_solid) | edge).mean())
    rep[k] = {"pixels": int(w * h), "mm_per_px": res, "agree_all": agree, "agree_excluding_2px_edges": inner}
    print(k, rep[k])
json.dump(rep, open(os.path.join(HERE, "overlay_report.json"), "w"), indent=1)
