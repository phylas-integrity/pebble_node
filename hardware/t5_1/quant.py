"""Quantised variants of the 3-64-64-2 posterior MLP (torch.ao eager mode, fbgemm, int8)."""
import copy, math
import numpy as np, torch
import torch.ao.quantization as tq
from common import MLP

torch.backends.quantized.engine = "fbgemm"


class QMLP(torch.nn.Module):
    """Same layers as amortized.MLP, with QuantStub/DeQuantStub; fc/relu fusable."""
    def __init__(self, d_in=3, h=64):
        super().__init__()
        self.quant = tq.QuantStub()
        self.fc1 = torch.nn.Linear(d_in, h); self.r1 = torch.nn.ReLU()
        self.fc2 = torch.nn.Linear(h, h); self.r2 = torch.nn.ReLU()
        self.fc3 = torch.nn.Linear(h, 2)
        self.dequant = tq.DeQuantStub()

    def forward(self, x):
        x = self.quant(x)
        x = self.r1(self.fc1(x)); x = self.r2(self.fc2(x))
        o = self.dequant(self.fc3(x))
        return o[:, 0], o[:, 1]


def float_to_qmlp(m: MLP) -> QMLP:
    q = QMLP(m.net[0].in_features)
    sd = m.state_dict()
    q.load_state_dict({"fc1.weight": sd["net.0.weight"], "fc1.bias": sd["net.0.bias"],
                       "fc2.weight": sd["net.2.weight"], "fc2.bias": sd["net.2.bias"],
                       "fc3.weight": sd["net.4.weight"], "fc3.bias": sd["net.4.bias"]}, strict=False)
    return q.eval()


def _fuse(q, qat=False):
    f = tq.fuse_modules_qat if qat else tq.fuse_modules
    return f(q, [["fc1", "r1"], ["fc2", "r2"]], inplace=False)


def skeleton(kind: str) -> QMLP:
    """Quantised-module structure to load a saved state_dict into."""
    q = QMLP().eval()
    if kind == "dynamic":
        return tq.quantize_dynamic(q, {torch.nn.Linear}, dtype=torch.qint8)  # fused-free dynamic (stubs inert)
    q = _fuse(q, qat=(kind == "qat"))
    q.qconfig = tq.get_default_qat_qconfig("fbgemm") if kind == "qat" else tq.get_default_qconfig("fbgemm")
    q = tq.prepare_qat(q.train()) if kind == "qat" else tq.prepare(q)
    return tq.convert(q.eval())


def dynamic_ptq(m: MLP):
    return tq.quantize_dynamic(float_to_qmlp(m), {torch.nn.Linear}, dtype=torch.qint8)


def static_ptq(m: MLP, Zcal: np.ndarray):
    q = _fuse(float_to_qmlp(m))
    q.qconfig = tq.get_default_qconfig("fbgemm")
    p = tq.prepare(q)
    with torch.no_grad():
        p(torch.tensor(Zcal, dtype=torch.float32))   # one pass over exactly the calibration samples
    return tq.convert(p.eval())


def qat(m: MLP, Ztr, ytr, epochs=10, lr=1e-4, bs=256, seed=0):
    torch.manual_seed(seed)
    q = _fuse(float_to_qmlp(m).train(), qat=True)
    q.qconfig = tq.get_default_qat_qconfig("fbgemm")
    p = tq.prepare_qat(q.train())
    opt = torch.optim.Adam(p.parameters(), lr=lr)
    Xt, yt = torch.tensor(Ztr, dtype=torch.float32), torch.tensor(ytr, dtype=torch.float32)
    g = torch.Generator().manual_seed(seed)
    for ep in range(epochs):
        p.train()
        perm = torch.randperm(len(Xt), generator=g)
        for i in range(0, len(Xt), bs):
            b = perm[i:i + bs]
            m_, lv = p(Xt[b])
            loss = 0.5 * (lv + (yt[b] - m_) ** 2 / torch.exp(lv)).mean()
            opt.zero_grad(); loss.backward(); opt.step()
        if ep >= 6:
            p.apply(tq.disable_observer)     # freeze observers for last epochs
    return tq.convert(p.eval())
