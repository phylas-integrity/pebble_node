"""TH.1a photon line source of one pebble from the T1.1 inventory + ENDF/B-VIII.0 decay lines (via measurement.gen_spectra).
python hardware_env/th1a/source_spectrum.py BURNUP COOLING_H OUT.json"""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np
from measurement import gen_spectra as G
from measurement import inventory as INV
from measurement import short_lived as SL


def build(b, h):
    E, I, K, lab = G.line_table()
    A = G.activities(b, h)                      # Bq per gHM, order G.ISO_ORDER
    rate = np.array([A[k] * i * INV.HM_G for k, i in zip(K, I)])   # photons/s per pebble
    return E, I, K, lab, A, rate


if __name__ == '__main__':
    b, h, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    E, I, K, lab, A, rate = build(b, h)
    per = collections.defaultdict(float); nl = collections.Counter()
    for l, r in zip(lab, rate):
        per[l] += r; nl[l] += 1
    d = {"scale": "toy", "burnup_GWd_tHM": b, "cooling_h": h, "hm_g_per_pebble": INV.HM_G,
         "hm_source": "measurement/inventory.py HM_G = 6.95 g heavy metal per pebble (S2 in measurement/sources.md; second-hand)",
         "line_cut": {"E_lo_keV": G.E_LO, "E_hi_keV": G.EMAX, "min_photons_per_decay": G.RI_MIN, "note": "T1.3 line table: modelling cut-off, not sourced; lines below 50 keV and below 0.1 percent per decay are dropped"},
         "decay_data": "ENDF/B-VIII.0 decay sublibrary, discrete gamma lines (MF8 MT457)",
         "inventory": "measurement/inventory.csv (T1.1 one-group depletion, ENDF/B-VIII.0) + measurement/short_lived.py",
         "n_lines": int(len(E)), "n_radiating_labels": len(per), "n_activity_nuclides": len(G.ISO_ORDER),
         "photons_per_s_total": float(rate.sum()),
         "by_label": {k: {"photons_per_s": per[k], "n_lines": nl[k]} for k in per},
         "activity_Bq_per_gHM": {n: float(a) for n, a in zip(G.ISO_ORDER, A)},
         "E_keV": [float(x) for x in E], "photons_per_s": [float(x) for x in rate]}
    json.dump(d, open(out, 'w'), indent=1)
    print(len(E), len(per), rate.sum())
    top = sorted(per.items(), key=lambda x: -x[1])[:6]; print(top)
