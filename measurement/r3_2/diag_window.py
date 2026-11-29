"""R3.2 attribution helper: composition of the simulated 646-676 keV window (read only; no model change)."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'measurement'))
from measurement import gen_spectra as G, peaks as P  # noqa: E402

NB, DET = 4096, 'hpge'
G.init_omega()
b = G.fima_to_gwd(G.FIMA_NABIELEK)
bg = G.default_background_cps(DET)
E, I, K, lab = G.line_table()
labA = np.array(lab)
edges = np.linspace(0.0, G.EMAX, NB + 1)
cen = 0.5 * (edges[1:] + edges[:-1])
win = (cen >= P.PAPER_WIN[0]) & (cen <= P.PAPER_WIN[1])
mu, w, rr, live = G.mu_nb(b, G.COOL_NAB, 1.0, bg, G.T_NAB, DET, NB, G.OMEGA[DET])
tot_w = (w * rr['M'][:, win].sum(1))
pk_w = (w * rr['peak'][:, win].sum(1))
cont_w = tot_w - pk_w
main = set()
for key, (nuc, e0) in G.T1_LINES.items():
    main |= set(np.where((labA == nuc) & (abs(E - e0) < 0.3))[0].tolist())
other_pk = [(int(j), labA[j], float(E[j]), float(pk_w[j])) for j in range(len(E)) if j not in main and pk_w[j] > 0.5]
other_pk.sort(key=lambda t: -t[3])
by_nuc_cont = {}
for j in range(len(E)):
    by_nuc_cont[labA[j]] = by_nuc_cont.get(labA[j], 0.0) + float(cont_w[j])
topc = dict(sorted(by_nuc_cont.items(), key=lambda kv: -kv[1])[:6])
mainpk = float(sum(pk_w[j] for j in main))
out = dict(window_total=float(mu[win].sum()), ambient=float(G.T_NAB * live * bg * G.bg_shape_nb(DET, NB)[win].sum()),
           four_main_peaks_in_window=mainpk, other_photopeaks_in_window_total=float(sum(t[3] for t in other_pk)),
           other_photopeaks_top=[dict(nuclide=t[1], energy_keV=t[2], window_counts=t[3]) for t in other_pk[:8]],
           continuum_in_window_total=float(cont_w.sum()), continuum_top_nuclides=topc,
           continuum_over_paper_background=float(cont_w.sum() / G.TABLE1['background']),
           continuum_plus_ambient_over_paper_background=float((cont_w.sum() + G.T_NAB * live * bg * G.bg_shape_nb(DET, NB)[win].sum()) / G.TABLE1['background']),
           la140_continuum_over_paper_background=float(by_nuc_cont.get('La140', 0.0) / G.TABLE1['background']))
json.dump(out, open(os.path.join(HERE, 'attribution_window.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
