"""T1.1: build one-group collapse integrals from ENDF/B-VIII.0 (NNDC zip) -> measurement/data/xs_collapse.json
Usage: python measurement/build_xs.py <dir with ENDF-B-VIII.0_neutrons/n-*.endf>
For each nuclide/reaction stores
  sig_M[T]      = int sigma(E) M(E;kT) dE           (Maxwellian-weighted, M normalised to 1), barns
  I_epi[T][m]   = int sigma(E) D(E)/E dE            (epithermal, per unit lethargy flux = 1), barns
with D(E) = 1/(1+(Ec/E)^4), Ec = m*kT (modelling choice, see sources.md), integrated up to EMAX.
Resolved range: s-wave resonance reconstruction (endf_min.sigma_res). Above it: s-wave unresolved
average (narrow-resonance form, LRF=2 URR only; LRF=1 URR (U-238, Pu-240) not included).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import endf_min as em

KB = 8.617333262e-5  # eV/K (CODATA 2018)
EMAX = 1.0e5
TS = [600.0, 800.0, 1000.0, 1200.0, 1400.0]
MULTS = [3.0, 5.0, 8.0]
NUCS = {  # name -> file
    'U235': '092_U_235', 'U238': '092_U_238', 'Pu239': '094_Pu_239', 'Pu240': '094_Pu_240', 'Pu241': '094_Pu_241',
    'Cs133': '055_Cs_133', 'Cs134': '055_Cs_134', 'Eu153': '063_Eu_153', 'Eu154': '063_Eu_154',
}


def urr_l0(path, rr_top):
    """list of (J, AMUN rows array(E, D, GX, GNO, GG, GF)) for l=0 for LRF=2 URR, or None"""
    L = em.sections(path)[(2, 151)]
    for i, l in enumerate(L):
        c = em.cont(l)
        if c[2] == 2 and c[3] == 2 and c[0] > 0 and c[1] > c[0]:
            break
    else:
        return None
    nro = em.cont(L[i])[4]
    k = i + 1
    if nro == 1:  # TAB1 for energy-dependent scattering radius
        _, _, _, _, nr, npt = em.cont(L[k])
        k += 1 + (2 * nr + 5) // 6 + (2 * npt + 5) // 6
    spi, ap, _, _, nls, _ = em.cont(L[k])
    k += 1
    awri, _, lval, _, njs, _ = em.cont(L[k])
    k += 1
    out = []
    for _ in range(njs):
        aj, _, intr, _, n1, ne = em.cont(L[k])
        k += 1
        nl = (n1 + 5) // 6
        vals = np.array([em.f(x) for x in em.fields(L[k:k + nl])][:n1])
        k += nl
        rows = vals[6:].reshape(-1, 6)
        out.append((aj, intr, rows))
    return spi, awri, out


def sigma_urr(E, spi, awri, blocks):
    cap = np.zeros_like(E)
    fis = np.zeros_like(E)
    k = em.KCONST * awri / (awri + 1) * np.sqrt(E)
    for aj, intr, rows in blocks:
        g = (2 * aj + 1) / (2 * (2 * spi + 1))
        def ip(col):
            if intr == 5 and np.all(rows[:, col] > 0):
                return np.exp(np.interp(np.log(E), np.log(rows[:, 0]), np.log(rows[:, col])))
            return np.interp(E, rows[:, 0], rows[:, col])
        D = ip(1)
        gx = np.interp(E, rows[:, 0], rows[:, 2])
        Gn = ip(3) * np.sqrt(E)
        Gg = ip(4)
        Gf = np.interp(E, rows[:, 0], rows[:, 5])
        G = Gn + Gg + Gf + gx
        pref = 2 * np.pi ** 2 / k ** 2 * g / D
        cap += pref * Gn * Gg / G
        fis += pref * Gn * Gf / G
    return cap, fis


def energy_grid(rr, top):
    base = np.logspace(-4, np.log10(top), int(300 * (np.log10(top) + 4)))
    pts = [base]
    for (l, arr) in rr['groups']:
        if l != 0:
            continue
        for row in arr:
            Er = row[0]
            if Er <= 0 or Er > top:
                continue
            if rr['lrf'] == 2:
                G = abs(row[2])  # GT
            else:
                G = abs(row[2]) + abs(row[3]) + abs(row[4]) + abs(row[5])
            hw = max(G, 1e-6 * Er) / 2
            m = np.array([0.0, 0.1, 0.25, 0.5, 1, 2, 4, 8, 16, 40, 100])
            m = np.concatenate([-m[1:], m])
            p = Er + m * hw
            pts.append(p[(p > 1e-4) & (p < top)])
    E = np.unique(np.concatenate(pts))
    return E


def maxwell(E, kT):
    return E / kT ** 2 * np.exp(-E / kT)


def main(ddir):
    out = {'_meta': {'EMAX_eV': EMAX, 'KB_eV_per_K': KB, 'T_K': TS, 'Ec_mults_kT': MULTS,
                     'join': 'D(E)=1/(1+(Ec/E)^4)', 'library': 'ENDF/B-VIII.0'}}
    for name, fn in NUCS.items():
        path = os.path.join(ddir, 'n-%s.endf' % fn)
        rr = em.mf2_resolved(path)
        top = rr['ehi']
        E1 = energy_grid(rr, top)
        c1, f1 = em.sigma_res(E1, rr)
        # MF3 background (zero at low energy for these evaluations) added in the resolved range
        res = {}
        for mt, key in ((102, 'c'), (18, 'f')):
            try:
                x, y, laws = em.pointwise(path, mt)
                res[key] = (x, y, laws)
            except KeyError:
                res[key] = None
        for key, arr in (('c', c1), ('f', f1)):
            if res[key] is not None:
                arr += em.interp_pw(E1, *res[key])
        # unresolved
        u = urr_l0(path, top)
        if u is not None and top < EMAX:
            spi, awri, blocks = u
            Eu = np.logspace(np.log10(top * 1.0000001), np.log10(EMAX), 150)
            c2, f2 = sigma_urr(Eu, spi, awri, blocks)
            E = np.concatenate([E1, Eu]); c = np.concatenate([c1, c2]); fi = np.concatenate([f1, f2])
            urr_note = 'urr_l0_LRF2'
        else:
            E, c, fi = E1, c1, f1
            urr_note = 'none (RRR only to %g eV)' % top
        entry = {'top_RRR_eV': top, 'urr': urr_note, 'sig_0.0253_c': float(np.interp(0.0253, E, c)),
                 'sig_0.0253_f': float(np.interp(0.0253, E, fi)), 'Emax_used_eV': float(E.max())}
        for lab, s in (('c', c), ('f', fi)):
            entry['sig_M_' + lab] = {}
            entry['I_epi_' + lab] = {}
            for T in TS:
                kT = KB * T
                w = maxwell(E, kT)
                m = E < 40 * kT
                # trapezoid on the pointwise grid; Maxwellian normalised on the same support
                norm = np.trapezoid(w[m], E[m])
                entry['sig_M_' + lab][str(int(T))] = float(np.trapezoid((s * w)[m], E[m]) / norm)
                entry['I_epi_' + lab][str(int(T))] = {}
                for mu in MULTS:
                    Ec = mu * kT
                    wt = 1.0 / (1.0 + (Ec / E) ** 4) / E
                    entry['I_epi_' + lab][str(int(T))][str(mu)] = float(np.trapezoid(s * wt, E))
        out[name] = entry
        print(name, urr_note, 'npts', len(E), 'c(0.0253)=%.4g f=%.4g' % (entry['sig_0.0253_c'], entry['sig_0.0253_f']), flush=True)
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(here, 'data'), exist_ok=True)
    with open(os.path.join(here, 'data', 'xs_collapse.json'), 'w') as fh:
        json.dump(out, fh, indent=1)


if __name__ == '__main__':
    main(sys.argv[1])
