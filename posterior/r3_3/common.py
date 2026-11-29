"""R3.3 shared functions: between-pass residual correlation, cluster bootstrap, equicorrelated sequential update."""
import numpy as np
NMAX = 6; SEEDB = 20261103; NB = 2000


def groups(key):
    uk, inv = np.unique(key, return_inverse=True)
    return uk, inv


def rho_est(T):
    """T columns n, s1, s2 summed over pebbles (rows or batches). cross-sum over ordered pairs = s1^2 - s2 per pebble."""
    T = np.atleast_2d(T)
    n, s1, s2, cr = T[:, 0], T[:, 1], T[:, 2], T[:, 3]
    npair = T[:, 4]
    return (cr / npair) / (s2 / n)


def stats(z, inv, ng):
    n = np.bincount(inv, minlength=ng).astype(float)
    s1 = np.bincount(inv, weights=z, minlength=ng); s2 = np.bincount(inv, weights=z * z, minlength=ng)
    return np.stack([n, s1, s2, s1 * s1 - s2, n * (n - 1)], 1)


def rho_with_ci(z, key):
    uk, inv = groups(key); ng = len(uk)
    T = stats(z, inv, ng)
    pt = float(rho_est(T.sum(0))[0])
    C = np.random.default_rng(SEEDB).multinomial(ng, np.ones(ng) / ng, size=NB).astype(float)
    bs = rho_est(C @ T)
    return pt, [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], ng


def filt_equi(key, pas, l, varl, m_inc, v_inc, rho):
    """Filtering posterior of B_k given observations l at passes <= k of the same pebble, with observation errors
    e_j ~ N(0, varl_j) pairwise correlated rho (equicorrelated), prior B_k = cumsum of D_j ~ N(m_j, v_j) independent.
    Exact Gaussian conditioning per row (<= 6 observations). rho = 0 reproduces posterior/t3_1/seq.filt."""
    n = len(key); mean = np.empty(n); var = np.empty(n)
    cm = np.cumsum(m_inc); cv = np.cumsum(v_inc)
    order = np.lexsort((pas, key)); i = 0
    while i < n:
        j = i
        while j < n and key[order[j]] == key[order[i]]:
            j += 1
        rows = order[i:j]
        for t in range(len(rows)):
            r = rows[:t + 1]; ks = pas[r].astype(int); k = ks[-1]
            P = cv[np.minimum.outer(ks, ks) - 1]                       # Cov(B_ki, B_kj)
            E = rho * np.sqrt(np.outer(varl[r], varl[r])); np.fill_diagonal(E, varl[r])
            S = P + E
            c = cv[np.minimum(ks, k) - 1]                               # Cov(B_k, B_ki)
            w = np.linalg.solve(S, c)
            mean[rows[t]] = cm[k - 1] + w @ (l[r] - cm[ks - 1])
            var[rows[t]] = cv[k - 1] - c @ w
        i = j
    return mean, var
