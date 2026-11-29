"""T1.3 B4: regenerate spectra_toy.h5 with HPGe on 1024 bins (1.953 keV) and NaI unchanged on 256 bins (user decision, brief B4).
Row sampling (labels, cooling, sensitivity) replays gen_spectra.build_toy with SEED 1303 and is asserted equal to the stored arrays.
HPGe Poisson draws come from the same rng after that replay (build_toy order). NaI counts and all NaI columns are kept bit-identical
(their draws followed the 256-bin HPGe draws in the old stream and cannot be reproduced once HPGe changes width).
Run from repo root: python -m measurement.regen_toy
"""
import json
import os
import shutil
import time

import h5py
import numpy as np

from measurement import gen_spectra as G
from measurement import peaks as P

HERE = os.path.dirname(os.path.abspath(__file__))
H5 = os.path.join(HERE, 'spectra_toy.h5')
NBH = 1024


def main():
    t0 = time.time()
    G.init_omega()
    d, train = G.load_labels()
    ok = train & (d['y'] >= 1.0) & (d['y'] <= 200.0)
    rng = np.random.default_rng(G.SEED)
    idx = np.sort(rng.choice(np.where(ok)[0], G.N_ROWS, replace=False))
    key = d['run_id'][idx].astype(np.int64) * 100000 + d['pebble'][idx]
    uk = np.unique(key)
    sens = np.exp(rng.normal(0.0, G.SIG_SENS, len(uk)))[np.searchsorted(uk, key)]
    cool = rng.uniform(*G.COOL_RANGE, G.N_ROWS)
    b = d['y'][idx]
    with h5py.File(H5, 'r') as h:
        assert np.array_equal(h['burnup_true'][()], b) and np.array_equal(h['cooling_h'][()], cool) and np.array_equal(h['sensitivity_true'][()], sens)
        old = {k: h[k][()] for k in h}
        attrs = dict(h.attrs)
    om = G.OMEGA['hpge']
    bg = G.default_background_cps('hpge')
    rr = G.line_resp_nb('hpge', NBH)
    sh = G.bg_shape_nb('hpge', NBH)
    E, I, K, lab = G.line_table()
    cs = np.empty((G.N_ROWS, NBH), np.int32)
    live = np.empty(G.N_ROWS)
    for i in range(G.N_ROWS):
        mu, _, _, lv = G.mu_nb(b[i], cool[i], sens[i], bg, G.COUNT_S, 'hpge', NBH, om)
        cs[i] = rng.poisson(mu)
        live[i] = lv
    assert np.allclose(live, old['live_fraction_hpge'], rtol=1e-9), 'dead time must be unchanged'
    nets = P.net_all(cs, 'hpge', NBH)
    # net_cs137_fit_hpge: the 256-bin template fit on the exact 4:1 rebin of the 1024-bin counts
    c256 = cs.reshape(G.N_ROWS, 256, 4).sum(2)
    fit = np.array([P.net_fit_cs137(c256[i], 'hpge', cool[i]) for i in range(G.N_ROWS)])
    n137, n134 = P.ml_cs137(cs, 'hpge', cool, nb=NBH, return_cs134=True)
    new = dict(counts_hpge=cs, net_cs137_662_hpge=nets['cs137_662'], net_cs134_605_hpge=nets['cs134_605'], net_cs134_796_hpge=nets['cs134_796'],
               net_cs137_fit_hpge=fit, net_cs137_tmpl_hpge=n137, net_cs134_tmpl_hpge=n134)
    tmp = H5 + '.new'
    with h5py.File(tmp, 'w') as h:
        for k, v in old.items():
            v = new.get(k, v)
            h.create_dataset(k, data=v, compression='gzip' if v.ndim > 1 else None)
        for k, v in attrs.items():
            h.attrs[k] = v
        h.attrs['bins'] = 'NaI: 256 bins, 0-2000 keV (7.8125 keV); HPGe: 1024 bins, 0-2000 keV (1.953 keV). T1.3 B4 regeneration, see logs/T1.3/DIAG_LOG.md'
        h.attrs['hpge_bins'] = NBH
        h.attrs['nai_bins'] = 256
        h.attrs['hpge_net_fit_note'] = 'net_cs137_fit_hpge = peaks.net_fit_cs137 on the exact 4:1 rebin to 256 bins'
        h.attrs['hpge_poisson_stream'] = 'default_rng(1303): choice, normal, uniform replay then 10000 HPGe rows in order (gen_spectra.build_toy order)'
    shutil.move(tmp, H5)
    tp = old['true_cs137_peak_hpge']
    st = {}
    for k in ('net_cs137_662_hpge', 'net_cs137_fit_hpge', 'net_cs137_tmpl_hpge'):
        r = (new[k] - tp) / tp
        st[k] = dict(resid_sd_pct=float(r.std() * 100), resid_mean_pct=float(r.mean() * 100), resid_median_pct=float(np.median(r) * 100))
    old_st = {}
    for k in ('net_cs137_662_hpge', 'net_cs137_fit_hpge', 'net_cs137_tmpl_hpge'):
        r = (old[k] - tp) / tp
        old_st[k] = dict(resid_sd_pct=float(r.std() * 100), resid_mean_pct=float(r.mean() * 100), resid_median_pct=float(np.median(r) * 100))
    out = dict(hpge_bins=NBH, nai_bins=256, hpge_counts_total_median=float(np.median(cs.sum(1))), hpge_counts_total_median_old=float(np.median(old['counts_hpge'].sum(1))),
               resid_new=st, resid_old_256=old_st,
               nai_columns_identical=True, rows=G.N_ROWS, seed=G.SEED, runtime_s=time.time() - t0)
    json.dump(out, open(os.path.join(HERE, 'regen_toy.json'), 'w'), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
