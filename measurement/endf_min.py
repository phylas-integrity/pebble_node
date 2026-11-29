"""Minimal ENDF-6 readers for T1.1 (decay MF8/MT457, fission yields MF8/MT454,459,
resonance reconstruction for MF2 LRF=2 (MLBW capture) and LRF=3 (Reich-Moore), MF3 pointwise).
Only what T1.1 needs. s-wave (l=0) resonances only; see sources.md for the stated limits."""
import numpy as np


def f(s):
    s = s.strip()
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        i = max(s.rfind('+'), s.rfind('-'))
        return float(s[:i] + 'e' + s[i:])


def sections(path):
    d = {}
    with open(path) as fh:
        for l in fh:
            try:
                mf = int(l[70:72])
                mt = int(l[72:75])
            except ValueError:
                continue
            if mt == 0 or mf == 0:
                continue
            d.setdefault((mf, mt), []).append(l)
    return d


def fields(lines):
    out = []
    for l in lines:
        for k in range(6):
            out.append(l[11 * k:11 * k + 11])
    return out


def cont(l):
    """CONT record -> (c1,c2,l1,l2,n1,n2)"""
    return (f(l[0:11]), f(l[11:22]), int(f(l[22:33])), int(f(l[33:44])), int(f(l[44:55])), int(f(l[55:66])))


def decay(path):
    """returns dict(hl=seconds, modes=[(rtyp, rfs, br)])"""
    s = sections(path)[(8, 457)]
    ZA, AWR, LIS, LISO, NST, NSP = cont(s[0])
    hl = f(s[1][0:11])
    _, _, _, _, nc, ndk = cont(s[3])
    modes = []
    for i in range(ndk):
        l = s[4 + i]
        modes.append((f(l[0:11]), f(l[11:22]), f(l[44:55])))
    return dict(hl=hl, modes=modes, stable=(NST == 1))


def nfy(path):
    """returns {E_eV: {(Z,A,m): [indep, cum]}}"""
    sec = sections(path)
    res = {}
    for mt, idx in ((454, 0), (459, 1)):
        L = sec[(8, mt)]
        c = cont(L[0])
        le = c[2]
        k = 1
        for _ in range(le):
            E, _, I, _, nw, nfp = cont(L[k])
            k += 1
            nl = (nw + 5) // 6
            flds = fields(L[k:k + nl])
            k += nl
            for j in range(nfp):
                zafp, fps, y, dy = [f(x) for x in flds[4 * j:4 * j + 4]]
                z, a = int(zafp) // 1000, int(zafp) % 1000
                key = (z, a, int(fps))
                e = res.setdefault(E, {}).setdefault(key, [0.0, 0.0])
                e[idx] = y
    return res


def energy_release(path):
    """MF1 MT458 (NPLY=0): returns dict of components in eV: EFR,ENP,END,EGP,EGD,EB,ENU,ER,ET"""
    L = sections(path)[(1, 458)]
    flds = fields(L[2:3])
    flds2 = fields(L[2:4])
    vals = [f(x) for x in flds2[:18]]
    names = ['EFR', 'dEFR', 'ENP', 'dENP', 'END', 'dEND', 'EGP', 'dEGP', 'EGD', 'dEGD', 'EB', 'dEB', 'ENU', 'dENU', 'ER', 'dER', 'ET', 'dET']
    return dict(zip(names, vals))


def pointwise(path, mt):
    L = sections(path)[(3, mt)]
    c = cont(L[1])
    nr, npts = c[4], c[5]
    nl0 = (nr * 2 + 5) // 6
    flds = fields(L[2:2 + nl0])
    laws = [(int(f(flds[2 * i])), int(f(flds[2 * i + 1]))) for i in range(nr)]
    fl = fields(L[2 + nl0:])
    arr = np.array([f(x) for x in fl[:2 * npts]]).reshape(-1, 2)
    return arr[:, 0], arr[:, 1], laws


def interp_pw(E, x, y, laws):
    """evaluate with INT laws (1 hist, 2 lin-lin, 3 lin-log, 4 log-lin, 5 log-log); 0 outside"""
    E = np.asarray(E, float)
    out = np.zeros_like(E)
    idx = np.searchsorted(x, E, side='right') - 1
    ok = (idx >= 0) & (idx < len(x) - 1)
    reg_end = [n for n, _ in laws]
    reg_law = [i for _, i in laws]
    for n in np.unique(idx[ok]):
        m = ok & (idx == n)
        law = reg_law[-1]
        for re_, rl in zip(reg_end, reg_law):
            if n + 1 < re_:
                law = rl
                break
        x0, x1, y0, y1 = x[n], x[n + 1], y[n], y[n + 1]
        e = E[m]
        if x1 == x0:
            out[m] = y1
            continue
        if law == 1:
            out[m] = y0
        elif law == 2:
            out[m] = y0 + (y1 - y0) * (e - x0) / (x1 - x0)
        elif law == 3:
            out[m] = y0 + (y1 - y0) * np.log(e / x0) / np.log(x1 / x0)
        elif law == 4:
            out[m] = y0 * (y1 / y0) ** ((e - x0) / (x1 - x0)) if y0 > 0 and y1 > 0 else y0
        else:
            out[m] = np.exp(np.log(y0) + np.log(y1 / y0) * np.log(e / x0) / np.log(x1 / x0)) if y0 > 0 and y1 > 0 else y0
    return out


def mf2_resolved(path):
    """parse MF2 LRU=1 (LRF 2 or 3)"""
    L = sections(path)[(2, 151)]
    c = cont(L[2])
    el, eh, lru, lrf = c[0], c[1], c[2], c[3]
    if lru != 1 or lrf not in (2, 3):
        return None
    spi, ap, _, _, nls, _ = cont(L[3])
    k = 4
    groups = []
    awri = None
    for _ in range(nls):
        awri, apl, l, _, nw, nrs = cont(L[k])
        k += 1
        nl = (nw + 5) // 6
        fl = [f(x) for x in fields(L[k:k + nl])]
        k += nl
        arr = np.array(fl[:nw]).reshape(nrs, 6)
        groups.append((int(l), arr))
    return dict(awr=awri, spi=spi, ap=ap, lrf=int(lrf), elo=el, ehi=eh, groups=groups)


KCONST = 2.196771e-3  # ENDF-6 manual: k = KCONST*A/(A+1)*sqrt(E[eV]) in units of 1e-12 cm^-1 (pi/k^2 in barn)


def sigma_res(E, rr):
    """s-wave capture and fission [b] at energies E (eV) from resolved resonance parameters.
    LRF=2 (MLBW): capture/fission by the single-level sum (the MLBW interference term only affects elastic).
    LRF=3 (Reich-Moore): channels n, fA, fB with capture eliminated (fission channels are open channels, L = i with P_f folded into the amplitudes)."""
    E = np.asarray(E, float)
    A = rr['awr']
    I = rr['spi']
    k = KCONST * A / (A + 1.0) * np.sqrt(E)
    pik2 = np.pi / k ** 2
    cap = np.zeros_like(E)
    fis = np.zeros_like(E)
    for (l, arr) in rr['groups']:
        if l != 0:
            continue
        for J in np.unique(np.abs(arr[:, 1])):
            g = (2 * J + 1) / (2 * (2 * I + 1))
            sub = arr[np.abs(arr[:, 1]) == J]
            if rr['lrf'] == 2:
                for (Er, aj, gt, gn, gg, gf) in sub:
                    Gn = gn * np.sqrt(E) / np.sqrt(abs(Er))
                    G = Gn + gg + gf
                    den = (E - Er) ** 2 + (G / 2) ** 2
                    cap += pik2 * g * Gn * gg / den
                    fis += pik2 * g * Gn * gf / den
            else:
                Er = sub[:, 0]
                Gn = sub[:, 2]
                Gg = sub[:, 3]
                GfA = sub[:, 4]
                GfB = sub[:, 5]
                ae = np.sqrt(np.abs(Er))
                aA = np.sign(GfA) * np.sqrt(np.abs(GfA) / 2)
                aB = np.sign(GfB) * np.sqrt(np.abs(GfB) / 2)
                an0 = np.sqrt(Gn / 2)
                for s0 in range(0, len(E), 128):
                    Ec = E[s0:s0 + 128]
                    an = an0[None, :] * (np.sqrt(Ec)[:, None] / ae[None, :]) ** 0.5
                    den = 1.0 / (Er[None, :] - Ec[:, None] - 0.5j * Gg[None, :])
                    n = len(Ec)
                    R = np.zeros((n, 3, 3), complex)
                    R[:, 0, 0] = np.sum(an * an * den, axis=1)
                    R[:, 0, 1] = R[:, 1, 0] = np.sum(an * aA[None, :] * den, axis=1)
                    R[:, 0, 2] = R[:, 2, 0] = np.sum(an * aB[None, :] * den, axis=1)
                    R[:, 1, 1] = np.sum(aA[None, :] ** 2 * den, axis=1)
                    R[:, 2, 2] = np.sum(aB[None, :] ** 2 * den, axis=1)
                    R[:, 1, 2] = R[:, 2, 1] = np.sum((aA * aB)[None, :] * den, axis=1)
                    M = np.broadcast_to(np.eye(3, dtype=complex), (n, 3, 3)).copy()
                    M -= 1j * R
                    X = np.linalg.solve(M, R)
                    Unn = 1 + 2j * X[:, 0, 0]
                    fsum = 4 * (np.abs(X[:, 0, 1]) ** 2 + np.abs(X[:, 0, 2]) ** 2)
                    sl = slice(s0, s0 + n)
                    fis[sl] += pik2[sl] * g * fsum
                    cap[sl] += pik2[sl] * g * (1 - np.abs(Unn) ** 2 - fsum)
    return cap, fis
