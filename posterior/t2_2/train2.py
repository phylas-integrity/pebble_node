import json, time, hashlib, os, sys
import h5py, numpy as np, torch
sys.path.insert(0, os.path.dirname(__file__))
from common2 import *
torch.set_num_threads(2); torch.manual_seed(2202); np.random.seed(2202)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sp = json.load(open(f"{ROOT}/posterior/split.json"))
f = h5py.File(f"{ROOT}/measurement/spectra_toy.h5", "r")
def load(idx):
    idx = np.array(sorted(idx))
    run, peb = f["run_id"][:][idx], f["pebble_id"][:][idx]
    S = sens_measured(run, peb, f["sensitivity_true"][:][idx])
    X, N = preprocess(f["counts_hpge"][:][idx], S, f["live_fraction_hpge"][:][idx], f["count_s"][:][idx])
    return idx, run, peb, X, S, f["burnup_true"][:][idx], N
tr, cal = load(sp["train"]), load(sp["cal"])
# validation (early stopping) = 12% of train clusters, so cal stays untouched for conformal
def b(r, p): return int(hashlib.sha256(f"v{r}:{p}".encode()).hexdigest()[:8], 16) % 100
isval = np.array([b(r, p) < 12 for r, p in zip(tr[1], tr[2])])
Xt, St, yt, Nt = tr[3][~isval], tr[4][~isval], tr[5][~isval] / Y_SCALE, tr[6][~isval]
Xv, Sv, yv, Nv = tr[3][isval], tr[4][isval], tr[5][isval] / Y_SCALE, tr[6][isval]
print("fit", len(yt), "val", len(yv), flush=True)
m = CNN(); npar = sum(p.numel() for p in m.parameters()); print("params", npar, flush=True)
opt = torch.optim.Adam(m.parameters(), 2e-3)
EP = 60; sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, EP)
def nll(mu, lv, y): return (0.5 * (lv + (y - mu) ** 2 * torch.exp(-lv))).mean()
Xt_t, St_t, yt_t, Nt_t = map(torch.from_numpy, (Xt, St, yt, Nt)); Xv_t, Sv_t, yv_t, Nv_t = map(torch.from_numpy, (Xv, Sv, yv, Nv))
t0 = time.time(); best = (1e9, None, 0); log = []
for ep in range(EP):
    m.train(); perm = torch.randperm(len(yt))
    for i in range(0, len(perm), 64):
        j = perm[i:i+64]
        mu, lv = m(Xt_t[j], St_t[j], Nt_t[j]); loss = nll(mu, lv, yt_t[j])
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 5.0); opt.step()
    sched.step(); m.eval()
    with torch.no_grad(): v = nll(*m(Xv_t, Sv_t, Nv_t), yv_t).item()
    log.append(v)
    if v < best[0]: best = (v, {k: x.clone() for k, x in m.state_dict().items()}, ep)
    el = time.time() - t0
    print(f"ep {ep} val_nll {v:.4f} t {el:.0f}s", flush=True)
    if el > 38 * 60: print("time cap"); break
m.load_state_dict(best[1])
torch.save(m.state_dict(), f"{ROOT}/posterior/t2_2/model2.pt")
json.dump(dict(params=npar, pool_len=POOL_LEN, train_seconds=time.time() - t0, best_epoch=best[2], best_val_nll_scaled=best[0],
               epochs_run=len(log), n_fit=int(len(yt)), n_val=int(len(yv)), val_curve=log),
          open(f"{ROOT}/posterior/t2_2/train_info2.json", "w"))
print("done", time.time() - t0)
