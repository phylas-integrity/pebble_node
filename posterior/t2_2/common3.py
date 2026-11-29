import numpy as np
from common2 import *
from measurement import gen_spectra as G
_BG = None
def bg_expected(live, count_s):
    global _BG
    if _BG is None: _BG = G.default_background_cps("hpge") * G.bg_shape_nb("hpge", 1024)
    return (np.asarray(live) * np.asarray(count_s))[:, None] * _BG[None, :]
def preprocess3(counts, s_meas, live, count_s):
    net = counts - bg_expected(live, count_s)
    d = (np.asarray(s_meas, np.float64) * np.asarray(live) * np.asarray(count_s))[:, None]
    x = (np.arcsinh(net / d) / 3.0).astype(np.float32)
    n = (np.log1p(counts.sum(1).astype(np.float64)) - 12.5).astype(np.float32)
    return x, n
