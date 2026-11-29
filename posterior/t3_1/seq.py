"""T3.1 pure functions: Gaussian likelihood extraction and the sequential filter (design in posterior/t3_1/DESIGN.md)."""
import numpy as np

NMAX = 6


def likelihood(mu, sd, a, w):
    """Divide the T2.1 posterior N(mu, sd^2) by the Gaussian training-label prior N(a, w^2); per-row arrays. Returns l, var_L, fallback mask."""
    prec = 1.0 / sd ** 2 - 1.0 / w ** 2
    fb = prec < 0.5 / sd ** 2
    prec = np.where(fb, 1.0 / sd ** 2, prec)
    l = np.where(fb, mu, (mu / sd ** 2 - a / w ** 2) / prec)
    return l, 1.0 / prec, fb


def filt(key, pas, l, varl, m_inc, v_inc):
    """Sequential update per pebble. Rows with finite l get an update; pebble-passes missing from the rows are only predicted through
    (the caller passes all observed rows; a gap in pass numbers triggers predict-only steps). Returns posterior mean, var per row."""
    n = len(key); mean = np.empty(n); var = np.empty(n)
    order = np.lexsort((pas, key)); i = 0
    while i < n:
        j = i
        while j < n and key[order[j]] == key[order[i]]:
            j += 1
        M, P, k0 = 0.0, 0.0, 0
        for r in order[i:j]:
            k = int(pas[r])
            for kk in range(k0 + 1, k + 1):          # predict through k0+1..k (gaps are predict-only)
                M += m_inc[kk - 1]; P += v_inc[kk - 1]
            k0 = k
            P1 = 1.0 / (1.0 / P + 1.0 / varl[r]); M = P1 * (M / P + l[r] / varl[r]); P = P1
            mean[r], var[r] = M, P
        i = j
    return mean, var


def rates(y, lo, thr=160.0):
    """decision = discharge iff lo > thr. Returns per-row (decide, fdis_flag, frel_flag)."""
    dec = lo > thr; truth = y >= thr
    return dec, dec & ~truth, (~dec) & truth
