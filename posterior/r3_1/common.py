import os, sys, numpy as np, torch, torch.nn as nn
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "posterior", "t2_2"))
from common3 import preprocess3, sens_measured, Y_SCALE, POOL_LEN, G
from posterior.t2_1_train_v2 import feats2

class Hybrid(nn.Module):
    """T2.2 attempt-3 conv stack unchanged; FC input = 512 conv + s term + log total counts + 4 T2.1 scalars + pass."""
    def __init__(self, pool_len=POOL_LEN, n_extra=7):
        super().__init__()
        self.c1 = nn.Conv1d(1, 16, 7, padding=3); self.c2 = nn.Conv1d(16, 32, 7, padding=3)
        self.pool = nn.AdaptiveAvgPool1d(pool_len); self.fc = nn.Linear(32 * pool_len + n_extra, 64); self.head = nn.Linear(64, 2)
    def forward(self, x, s, n, z):  # z: (B,5) = asinh r137, asinh r134, 1/sqrt n137, 1/sqrt n134, pass/10
        h = torch.relu(self.c1(x[:, None, :])); h = torch.relu(self.c2(h)); h = self.pool(h).flatten(1)
        h = torch.relu(self.fc(torch.cat([h, (s[:, None] - 1.0) * 5.0, n[:, None], z], 1)))
        o = self.head(h); return o[:, 0], o[:, 1].clamp(-12, 6)

def predict(model, X, S, N, Z, bs=512):
    model.eval(); mu, lv = [], []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            m, l = model(*[torch.from_numpy(np.ascontiguousarray(a[i:i+bs])) for a in (X, S, N, Z)]); mu.append(m.numpy()); lv.append(l.numpy())
    return np.concatenate(mu) * Y_SCALE, np.exp(0.5 * np.concatenate(lv)) * Y_SCALE

def scalars(n137, n134, pas, sm, live, cs, R0):
    return feats2(n137, n134, pas, sm, live, cs, R0)[:, [0, 1, 2, 3, 4]]
