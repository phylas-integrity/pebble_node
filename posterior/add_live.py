"""Append live_fraction_hpge / live_fraction_nai to posterior/testsets/test_s*.h5 (conductor request). Deterministic dead-time model
(gen_spectra.mu_nb live factor); counts, seeds and all other columns untouched. Also updates READY.json."""
import json, os
import h5py, numpy as np
from measurement import gen_spectra as G
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(ROOT, "posterior", "testsets")
G.init_omega()
bg = {d: G.default_background_cps(d) for d in ("hpge", "nai")}
nb = {"hpge": 1024, "nai": 256}
for s in (0.70, 0.85, 1.00, 1.15, 1.30):
    with h5py.File(os.path.join(T, "test_s%.2f.h5" % s), "a") as h:
        b, c, cs = h["burnup_true"][()], h["cooling_h"][()], h["count_s"][()]
        for d in ("hpge", "nai"):
            lv = np.array([G.mu_nb(b[i], c[i], s, bg[d], cs[i], d, nb[d], G.OMEGA[d])[3] for i in range(len(b))])
            if "live_fraction_" + d in h: del h["live_fraction_" + d]
            h.create_dataset("live_fraction_" + d, data=lv)
    print(s, flush=True)
r = json.load(open(os.path.join(T, "READY.json")))
r["added_columns"] = ["live_fraction_hpge", "live_fraction_nai"]
r["live_fraction_note"] = "per spectrum, gen_spectra.mu_nb dead-time live factor at the test sensitivity; counts unchanged"
json.dump(r, open(os.path.join(T, "READY.json"), "w"), indent=1)
# consistency check against the stored toy-set values (256 bin nai / hpge definition)
with h5py.File(os.path.join(ROOT, "measurement", "spectra_toy.h5")) as f:
    i = np.arange(0, 10000, 997)
    for d in ("hpge", "nai"):
        v = [G.mu_nb(f["burnup_true"][j], f["cooling_h"][j], f["sensitivity_true"][j], bg[d], f["count_s"][j], d, nb[d], G.OMEGA[d])[3] for j in i]
        print(d, "max abs diff vs toy", float(np.abs(np.array(v) - f["live_fraction_" + d][i]).max()))
