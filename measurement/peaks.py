"""T1.3 net photopeak counts: peak window minus a linear continuum estimated from two side bands (256-bin, 0-2 MeV grid).

    from measurement import peaks as P
    net = P.net_peak(counts, 'hpge', 661.657)                 # works on [..., 256] arrays
    P.net_all(counts, 'nai')                                  # dict: cs137_662, cs134_605, cs134_796  (net counts)
Peak lines (keV): Cs-137 (Ba-137m) 661.657, Cs-134 604.721 and 795.864 (ENDF/B-VIII.0 decay data, see gen_spectra.line_table).
Window: bins whose centre lies within +-WIN_K * FWHM(E) of the line (always at least the bin holding the line);
side bands: NSB bins on each side after GAP bins of clearance. The estimate for each window bin is the straight line through
the two side-band mean levels (at the side-band centroids). Bin width 7.8125 keV (HPGe FWHM about 2 keV is inside one bin).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from measurement import response as R  # noqa: E402

NB, EMAX = 256, 2000.0
BINW = EMAX / NB
LINES = {'cs137_662': 661.657, 'cs134_605': 604.721, 'cs134_796': 795.864}
WIN_K = {'hpge': 1.5, 'nai': 1.0}      # half-width in FWHM (modelling choice, not sourced)
NSB = {'hpge': 2, 'nai': 3}
GAP = {'hpge': 1, 'nai': 0}
LINE_CUT = 0.01        # HPGe side bands skip bins holding a catalogued line with >= 1 photon per 100 decays (ENDF/B-VIII.0 table)


def layout(det, E0, nb=NB):
    """nb: number of bins on the 0-2 MeV grid (default 256 = unchanged behaviour; 1024 for the regenerated HPGe toy columns, T1.3 B4)."""
    BINW = EMAX / nb
    cen = (np.arange(nb) + 0.5) * BINW
    c0 = int(E0 // BINW)
    f = float(R.fwhm(det, E0))
    win = np.where(abs(cen - E0) <= WIN_K[det] * f)[0]
    if c0 not in win:
        win = np.union1d(win, [c0])
    lo, hi = win.min(), win.max()
    if det == 'nai':          # unresolved lines everywhere: plain adjacent bands (this estimator is biased for NaI, see report)
        return win, np.arange(lo - GAP[det] - NSB[det], lo - GAP[det]), np.arange(hi + GAP[det] + 1, hi + GAP[det] + 1 + NSB[det])
    # HPGe: side-band bins are the NSB nearest bins on each side (after GAP) that contain no catalogued line of intensity >= LINE_CUT
    from measurement import gen_spectra as G
    El, Il, _, _ = G.line_table()
    busy = set(int(e // BINW) for e, i in zip(El, Il) if i >= LINE_CUT)
    left, b = [], lo - GAP[det] - 1
    while len(left) < NSB[det] and b > 0:
        if b not in busy:
            left.append(b)
        b -= 1
    right, b = [], hi + GAP[det] + 1
    while len(right) < NSB[det] and b < nb - 1:
        if b not in busy:
            right.append(b)
        b += 1
    return win, np.array(sorted(left)), np.array(right)


def net_peak(counts, det, E0, return_cont=False, nb=NB):
    counts = np.asarray(counts, float)
    win, left, right = layout(det, E0, nb)
    xl, xr = left.mean(), right.mean()
    yl, yr = counts[..., left].mean(-1), counts[..., right].mean(-1)
    slope = (yr - yl) / (xr - xl)
    cont = yl[..., None] + slope[..., None] * (win - xl)
    gross = counts[..., win]
    net = (gross - cont).sum(-1)
    return (net, cont.sum(-1)) if return_cont else net


def net_all(counts, det, nb=NB):
    return {k: net_peak(counts, det, e, nb=nb) for k, e in LINES.items()}


def window_truth(mu_peak, det, E0):
    """sum of the model's photopeak-only expected counts in the same window (includes neighbouring lines for NaI)."""
    win, _, _ = layout(det, E0)
    return np.asarray(mu_peak)[..., win].sum(-1)


# ---- template fit (used for NaI, where the side-band estimator is unusable) -------------------------------------------
GROUPS = {'cs137': ['Ba137m'], 'cs134': ['Cs134'], 'zr95': ['Zr95'], 'nb95': ['Nb95', 'Nb95m'], 'ce144': ['Ce144', 'Pr144'],
          'ru106': ['Ru106', 'Rh106'], 'eu154': ['Eu154']}
FIT_RANGE = (250.0, 1100.0)    # keV, modelling choice
_T = {}


def templates(det, cooling_h, b_nominal=84.0):
    """per-group expected-spectrum templates [n_groups, 256] (counts per unit live second, arbitrary common scale) and the
    photopeak-only total of the Cs-137 group (counts in the 662 keV peak at the template amplitude)."""
    cooling_h = float(round(cooling_h))   # template cooling rounded to 1 h (shape change over 1 h is negligible vs counting noise)
    k = (det, cooling_h, round(b_nominal, 3))
    if k not in _T:
        from measurement import gen_spectra as G
        E, I, K, lab = G.line_table()
        rr = G.line_resp(det)
        A = G.activities(b_nominal, cooling_h)
        w = A[K] * I
        lab = np.array(lab)
        T, P = [], None
        for g, ls in GROUPS.items():
            m = np.isin(lab, ls)
            T.append((w[m, None] * rr['M'][m]).sum(0))
            if g == 'cs137':
                P = float((w[m, None] * rr['peak'][m]).sum())
        _T[k] = (np.array(T), P)
    return _T[k]


def net_fit_cs137(counts, det, cooling_h):
    """Poisson-weighted least squares of the spectrum in FIT_RANGE on the group templates (iterated weights 1/max(fit,1)).
    Returns the Cs-137 662 keV photopeak counts implied by the fitted Cs-137 amplitude (shape [...])."""
    T, P = templates(det, cooling_h)
    cen = (np.arange(NB) + 0.5) * BINW
    m = (cen >= FIT_RANGE[0]) & (cen <= FIT_RANGE[1])
    A = T[:, m].T                                   # [bins, groups]
    sc = A.sum(0)
    A = A / sc                                      # unit-sum templates
    y = np.asarray(counts, float)[..., m]
    w = 1.0 / np.maximum(y, 1.0)
    for _ in range(4):
        AtW = A.T[None] * w[:, None, :] if y.ndim > 1 else A.T * w
        M = AtW @ A
        a = np.linalg.solve(M + 1e-12 * np.eye(M.shape[-1]), (AtW @ y[..., None])[..., 0, None] if False else np.einsum('...gb,...b->...g', AtW, y)[..., None])[..., 0]
        fit = np.maximum(np.einsum('bg,...g->...b', A, a), 0.0)
        w = 1.0 / np.maximum(fit, 1.0)
    return a[..., 0] / sc[0] * P


# ---- REWORK 3: multi-component Poisson maximum-likelihood estimator (pre-registered E1-E5 in sources_T1_3.md) ------------------
REF_B = 62.25                # GWd/tHM, FIXED reference burnup for the templates (median of the toy sample; the estimator never sees the true burnup)
ML_WIN = (550.0, 900.0)      # keV fit window
ML_ITERS = 3000              # fixed number of EM iterations
ML_GROUPS = {'cs137': ['Ba137m'], 'cs134': ['Cs134'], 'i132': ['I132', 'Te132'], 'nb97': ['Nb97', 'Nb97m', 'Zr97'], 'la140': ['La140', 'Ba140']}
_MT = {}


def ml_templates(det, cooling_h, nb=256):
    """unit-sum (over the fit window) component columns A [bins_in_window, 10], window mask, and the photopeak conversion
    factors (net photopeak counts per unit amplitude) for Cs-137 662 and Cs-134 605. Uses REF_B, never the true burnup."""
    cooling_h = float(round(cooling_h))
    k = (det, cooling_h, nb)
    if k in _MT:
        return _MT[k]
    from measurement import gen_spectra as G
    E, I, K, lab = G.line_table()
    rr = G.line_resp_nb(det, nb)
    w = (G.activities(REF_B, cooling_h)[K]) * I
    lab = np.array(lab)
    edges = np.linspace(0.0, EMAX, nb + 1)
    cen = 0.5 * (edges[1:] + edges[:-1])
    m = (cen >= ML_WIN[0]) & (cen <= ML_WIN[1])
    cols, pk = [], {}
    taken = np.zeros(len(lab), bool)
    for g, ls in ML_GROUPS.items():
        s = np.isin(lab, ls)
        taken |= s
        cols.append((w[s, None] * rr['M'][s]).sum(0))
        if g == 'cs137':
            pk['cs137'] = float((w[s, None] * rr['peak'][s]).sum())
        if g == 'cs134':
            s2 = s & (abs(E - LINES['cs134_605']) < 0.01)
            pk['cs134'] = float((w[s2, None] * rr['peak'][s2]).sum())
    cols.append((w[~taken, None] * rr['M'][~taken]).sum(0))
    from measurement import gen_spectra as G2
    cols.append(G2.bg_shape_nb(det, nb))
    x = np.clip((cen - ML_WIN[0]) / (ML_WIN[1] - ML_WIN[0]), 0, 1)
    cols += [np.ones(nb), x, 1.0 - x]
    T = np.array(cols)[:, m]
    S = T.sum(1)
    A = (T / S[:, None]).T
    conv = dict(cs137=pk['cs137'] / S[0], cs134=pk['cs134'] / S[1])
    _MT[k] = (A, m, conv)
    return _MT[k]


def _em(y, A, iters):
    n, K = y.shape[0], A.shape[1]
    a = np.repeat(y.sum(1, keepdims=True) / K, K, 1)
    for _ in range(iters):
        mu = np.maximum(a @ A.T, 1e-12)
        a = a * ((y / mu) @ A)
    return a


def ml_cs137(counts, det, cooling_h, nb=256, iters=None, return_cs134=False, chunk=400):
    """Net Cs-137 662 keV photopeak counts from the 10-component Poisson ML fit. counts [..., nb]; cooling_h scalar or one value per row.
    Arguments contain no burnup. Returns net (and net Cs-134 605 keV photopeak counts if return_cs134)."""
    iters = ML_ITERS if iters is None else iters
    c = np.asarray(counts, float)
    shp = c.shape[:-1]
    c = c.reshape(-1, nb)
    cool = np.broadcast_to(np.asarray(cooling_h, float), (c.shape[0],)).round()
    n137, n134 = np.empty(c.shape[0]), np.empty(c.shape[0])
    for ch in np.unique(cool):
        A, m, conv = ml_templates(det, ch, nb)
        idx = np.where(cool == ch)[0]
        for s in range(0, len(idx), chunk):
            ii = idx[s:s + chunk]
            a = _em(c[ii][:, m], A, iters)
            n137[ii] = a[:, 0] * conv['cs137']
            n134[ii] = a[:, 1] * conv['cs134']
    n137, n134 = n137.reshape(shp), n134.reshape(shp)
    return (n137, n134) if return_cs134 else n137


# ---- REWORK 4: the paper's estimator (pre-registered F3 in sources_T1_3.md) --------------------------------------------------
PAPER_LINES = (657.9, 661.6, 664.6, 667.7)    # keV, Nb-97, Cs-137, Ce-143, I-132 (Nabielek 2018 Table 1)
PAPER_EDGE = 668.0                            # keV, La-140 Compton edge
PAPER_WIN = (646.0, 676.0)
FWHM_PER_SIGMA = 2.3548200450309493


def paper_design(nb, fwhm, win=PAPER_WIN, lines=PAPER_LINES, edge=PAPER_EDGE):
    """design matrix [bins_in_window, 5] (four unit-area Gaussians integrated over the bin, then the 2:1 step) and the bin indices."""
    from scipy.special import ndtr
    edges = np.linspace(0.0, EMAX, nb + 1)
    cen = 0.5 * (edges[1:] + edges[:-1])
    if nb == 4096:
        idx = np.where((cen >= win[0]) & (cen <= win[1]))[0]
    else:   # coarse grid: every bin overlapping the window
        idx = np.where((edges[1:] > win[0]) & (edges[:-1] < win[1]))[0]
    lo, hi = edges[idx], edges[idx + 1]
    sg = fwhm / FWHM_PER_SIGMA
    cols = [ndtr((hi - e) / sg) - ndtr((lo - e) / sg) for e in lines]
    below = np.clip(np.minimum(hi, edge) - lo, 0, None)     # width of the bin below the edge (relative height 2)
    above = np.clip(hi - np.maximum(lo, edge), 0, None)     # width above the edge (relative height 1)
    cols.append((2.0 * below + above))
    return np.array(cols).T, idx


def paper_ls(win_counts, nb, fwhm, **kw):
    """ordinary linear least squares of the window counts on the F3 design; win_counts [..., bins_in_window]. Returns amplitudes [..., 5] (areas of 4 peaks, background)."""
    D, idx = paper_design(nb, fwhm, **kw)
    pinv = np.linalg.pinv(D)                          # [5, bins]
    return np.asarray(win_counts, float) @ pinv.T
