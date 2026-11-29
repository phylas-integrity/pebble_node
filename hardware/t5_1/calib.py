"""Pilot: find count times giving mean 90% width ~ 5 and ~ 2.4 GWd/tHM on test (a)."""
import sys, json, numpy as np, torch
from common import *
d, model = load_features(); S = split_masks(d); y = d["y"]
tr = train_rows(S)
out = {}
for a in sys.argv[1:]:
    t,se=(a.split(':')+[None])[:2]; t=float(t); se=None if se is None else float(se)
    X = regen_X(d, model, t, sigma_eff=se, seed=int(t * 10) % 1000 + 1)
    Z, xm, xs = standardise(X, S)
    ym, ys = y[tr].mean(), y[tr].std()
    m, info = fit_nll(Z[tr], (y[tr] - ym) / ys, Z[S["val"]], (y[S["val"]] - ym) / ys)
    mu, sg = predict(m.eval(), Z[S["test_a"]], ym, ys)
    w = float(np.mean(2 * Z90 * sg)); cov = float(np.mean(np.abs(y[S["test_a"]] - mu) <= Z90 * sg))
    print(t,se, "width", w, "cov", cov, info, flush=True)
