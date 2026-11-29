"""T2.2 shared: preprocessing and model. HPGe 1024-bin spectra -> 1D CNN -> (mu, log sigma^2) of burnup [GWd/tHM]."""
import numpy as np, torch, torch.nn as nn
POOL_LEN = 16
Y_SCALE = 100.0  # burnup / 100 -> network target units


def preprocess(counts, s_meas, live_frac, count_s):
    """Attempt 2: x = log1p(counts/(s_meas*live_fraction*count_s))/3 (s-invariant); extra scalar log1p(sum raw counts)-12.5."""
    d = (np.asarray(s_meas, np.float64) * np.asarray(live_frac) * np.asarray(count_s))[:, None]
    x = (np.log1p(counts / d) / 3.0).astype(np.float32)
    n = (np.log1p(counts.sum(1).astype(np.float64)) - 12.5).astype(np.float32)
    return x, n


def sens_measured(run, peb, s_true, seed=2202):
    """sensitivity_measured = s_true*(1+N(0,0.02)), one draw per pebble key (run_id, pebble_id), deterministic."""
    out = np.empty(len(s_true), np.float32)
    cache = {}
    for i, (r, p) in enumerate(zip(run, peb)):
        k = (int(r), int(p))
        if k not in cache:
            cache[k] = np.random.default_rng([seed, k[0], k[1]]).normal(0, 0.02)
        out[i] = s_true[i] * (1 + cache[k])
    return out


class CNN(nn.Module):
    def __init__(self, pool_len=POOL_LEN):
        super().__init__()
        self.c1 = nn.Conv1d(1, 16, 7, padding=3)
        self.c2 = nn.Conv1d(16, 32, 7, padding=3)
        self.pool = nn.AdaptiveAvgPool1d(pool_len)
        self.fc = nn.Linear(32 * pool_len + 2, 64)
        self.head = nn.Linear(64, 2)

    def forward(self, x, s, n):
        h = torch.relu(self.c1(x[:, None, :]))
        h = torch.relu(self.c2(h))
        h = self.pool(h).flatten(1)
        h = torch.relu(self.fc(torch.cat([h, (s[:, None] - 1.0) * 5.0, n[:, None]], 1)))
        o = self.head(h)
        return o[:, 0], o[:, 1].clamp(-12, 6)  # mu, log sigma^2 (in y/100 units)


def predict(model, X, S, N, bs=512):
    model.eval(); mu, lv = [], []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            m, l = model(torch.from_numpy(X[i:i+bs]), torch.from_numpy(S[i:i+bs]), torch.from_numpy(N[i:i+bs]))
            mu.append(m.numpy()); lv.append(l.numpy())
    mu = np.concatenate(mu) * Y_SCALE
    sig = np.exp(0.5 * np.concatenate(lv)) * Y_SCALE
    return mu, sig
