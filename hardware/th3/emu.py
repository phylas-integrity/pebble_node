"""Bit-exact numpy emulation of the hls4ml Dense/ReLU MLP in ap_fixed<W,I,AP_RND,AP_SAT> (T5.2 w12_4_rnd_sat structure)."""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
T52 = os.path.join(HERE, "..", "t5_2")
LAYERS = [("net_0", 3, 64), ("net_2", 64, 64), ("net_4", 64, 2)]


class Fx:
    def __init__(s, W, I):
        s.W, s.I, s.F = W, I, W - I
        s.lo, s.hi = -(1 << (W - 1)), (1 << (W - 1)) - 1

    def sat(s, v):
        return np.clip(v, s.lo, s.hi)

    def from_float(s, x):  # AP_RND: floor(x*2^F + 0.5), then SAT
        return s.sat(np.floor(np.asarray(x, np.float64) * (1 << s.F) + 0.5).astype(np.int64))


def load_weights(fx):
    Wt = np.load(os.path.join(T52, "weights.npz"))
    return [(fx.from_float(Wt[n + "_weight"].T), fx.from_float(Wt[n + "_bias"])) for n, _, _ in LAYERS]  # w: [in,out]


def forward(fx, params, Z):
    """params: list of (w[in,out], b[out]) int codes; Z float inputs. Returns (mu, lv) as floats."""
    h = fx.from_float(Z).astype(np.int32)
    for li, (w, b) in enumerate(params):
        acc = np.broadcast_to(b.astype(np.int32), (h.shape[0], b.shape[0])).copy()
        for i in range(w.shape[0]):
            prod = np.clip((h[:, i:i + 1] * w[i].astype(np.int32)[None, :] + (1 << (fx.F - 1))) >> fx.F, fx.lo, fx.hi)  # product cast to accum_t
            acc = np.clip(acc + prod, fx.lo, fx.hi, out=acc)
        h = np.maximum(acc, 0) if li < len(params) - 1 else acc
    out = h.astype(np.float64) / (1 << fx.F)
    return out[:, 0], out[:, 1]


def flip(fx, params, flat_idx, bit):
    """Flip bits in the W-bit two's-complement codes. flat_idx indexes the concatenated [w0,b0,w1,b1,w2,b2] vector."""
    arrs = [a.copy() for p in params for a in p]
    sizes = [a.size for a in arrs]
    off = np.cumsum([0] + sizes)
    mask = (1 << fx.W) - 1
    for g, b in zip(flat_idx, bit):
        a = int(np.searchsorted(off, g, side="right") - 1)
        f = arrs[a].reshape(-1)
        u = (int(f[g - off[a]]) & mask) ^ (1 << int(b))
        f[g - off[a]] = u - (1 << fx.W) if u >> (fx.W - 1) else u
    return [(arrs[0], arrs[1]), (arrs[2], arrs[3]), (arrs[4], arrs[5])]


def n_params(params):
    return sum(a.size for p in params for a in p)
