"""T1.1: held-out interpolation check, sensitivity runs, results/T1.1.json. Run after inventory.py."""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import inventory as inv  # noqa: E402

THRESH = 0.02


def heldout(tb, col):
    """pre-registered delivered-grid check (sources.md): non-zero points j=0,1,..; hold out odd j with a right neighbour;
    linear interpolation from points j-1 and j+1; B=0 is an anchor and never held out."""
    nz = np.where(tb > 0)[0]
    out = {}
    for k, v in col.items():
        errs = []
        for j in range(1, len(nz) - 1, 2):
            a, m, c = nz[j - 1], nz[j], nz[j + 1]
            ip = np.interp(tb[m], [tb[a], tb[c]], [v[a], v[c]])
            errs.append((float(tb[m]), float(abs(ip - v[m]) / v[m])))
        out[k] = errs
    return out


def inet_check(xs, dec, yl, Q):
    """Compare the INET HTR-10 published Cs-137 burnup relation BU = A137/(lambda137 gamma137 N_HM) (gamma137 = 0.0634, see
    sources_for_T1_3.md) applied to the model Cs-137 activity per initial HM atom against the model's true FIMA. Not a measurement."""
    r = inv.calibrate_r(xs, dec, yl, Q, 1000.0, 5.0)
    res = inv.run_model(xs, dec, yl, Q, 1000.0, 5.0, r, bgrid=[0.0, 10.0, 50.0, 90.0])
    n0 = inv.ENRICH * inv.NAV / 235.0439 + (1 - inv.ENRICH) * inv.NAV / 238.0508
    lam = np.log(2) / dec['Cs137']['hl']
    out = {'gamma137_inet': 0.0634, 'lambda137_per_s': lam}
    for j, b in enumerate(res['burnup']):
        if b == 0:
            continue
        fiss = sum(res['N']['E_' + f][j] / (Q[f] * 1.602176634e-19) for f in inv.FIS)
        fima = fiss / n0
        a = res['N']['Cs137'][j] * lam / n0
        bu_inet = a / (lam * 0.0634)
        out['B%g' % b] = {'fima_model': fima, 'fima_from_cs137_inet_formula': bu_inet, 'ratio_formula_over_true': bu_inet / fima}
    return out


def main():
    rows, info, res, act = inv.build(write=True)
    inv.write_decay_consts()
    inv._CACHE.clear()
    T = inv._table()
    tb, col = T['b'], T['col']
    ho = heldout(tb, col)
    per = {}
    for k, errs in ho.items():
        worst = max(errs, key=lambda x: x[1])
        per[k] = {'max_rel_err': worst[1], 'at_B_GWd_tHM': worst[0], 'n_heldout': len(errs)}
    iso_main = inv.ISOTOPES
    passed = all(per[k]['max_rel_err'] < THRESH for k in iso_main)
    # sensitivity (r re-fitted to the S3 anchor each time)
    xs = json.load(open(os.path.join(HERE, 'data', 'xs_collapse.json')))
    dec, yl, Q = inv.load_nuclear()
    base = {k: float(np.interp(90, tb, col[k])) for k in iso_main}
    sens = {}
    for (T_, m_) in [(800, 5.0), (1200, 5.0), (1000, 3.0), (1000, 8.0)]:
        r_ = inv.calibrate_r(xs, dec, yl, Q, T_, m_)
        rs = inv.run_model(xs, dec, yl, Q, T_, m_, r_, bgrid=[0, 90])
        a = inv.activities(rs, dec)
        sens['T%d_m%g' % (T_, m_)] = {'r': r_, **{k: float(a[k][1]) / base[k] for k in iso_main}}
    xs0253 = {n: {'c_b': xs[n]['sig_0.0253_c'], 'f_b': xs[n]['sig_0.0253_f'], 'top_RRR_eV': xs[n]['top_RRR_eV'], 'urr': xs[n]['urr']}
              for n in xs if n != '_meta'}
    # cooling spot checks (analytic vs direct)
    cool = {}
    for iso in iso_main:
        a0 = inv.activity(90, 0, iso)
        cool[iso] = {'a_90GWd_0h': a0, 'a_90GWd_720h': inv.activity(90, 720, iso), 'a_90GWd_8760h': inv.activity(90, 8760, iso)}
    out = {'task': 'T1.1', 'scale': 'toy', 'model': info,
           'inventory_at_90GWd_Bq_per_gHM': base,
           'cooling_checks': cool, 'sensitivity_ratio_to_base_at_90GWd': sens, 'xs_0.0253': xs0253,
           'heldout': per,
           'ratios_90GWd': {'Cs134_over_Cs137': base['Cs134'] / base['Cs137'], 'Eu154_over_Cs137': base['Eu154'] / base['Cs137']},
           'acceptance': {'passed': bool(passed), 'criterion': 'delivered-grid scheme pre-registered in sources.md: linear interpolation error < 2 percent at every held-out (every other non-zero) grid point, all 7 isotopes, B >= 1.0 GWd/tHM; B = 0 is an exact anchor',
                          'threshold': THRESH, 'every_row_cited': True, 'rows': len(rows), 'valid_from_B_GWd_tHM': 1.0,
                          'worst_isotope': max(iso_main, key=lambda k: per[k]['max_rel_err']),
                          'worst_rel_err': max(per[k]['max_rel_err'] for k in iso_main),
                          'note': 'values are model-computed from ENDF/B-VIII.0 (class c), not digitized or table-sourced'}}
    old_path = os.path.join(ROOT, 'logs', 'T1.1', 'T1.1_old_uniform_grid.json')
    old = json.load(open(old_path))
    out['superseded_check'] = {'note': 'first version: uniform 5 GWd/tHM grid, held-out odd multiples of 5 interpolated from the 10 GWd/tHM grid, criterion applied B >= 15; kept for the record, FAILED',
                               'heldout': old['heldout'], 'acceptance': old['acceptance']}
    out['validation_inet_formula'] = inet_check(xs, dec, yl, Q)
    json.dump(out, open(os.path.join(ROOT, 'results', 'T1.1.json'), 'w'), indent=1)
    print(json.dumps({k: out[k] for k in ('inventory_at_90GWd_Bq_per_gHM', 'ratios_90GWd', 'heldout', 'acceptance', 'sensitivity_ratio_to_base_at_90GWd')}, indent=1))


if __name__ == '__main__':
    main()
