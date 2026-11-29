import json, time, hashlib, os, sys
import h5py, numpy as np, torch
from common import *
from measurement import peaks as P
torch.set_num_threads(4); torch.manual_seed(3303); np.random.seed(3303)
EP = 30; t0 = time.time()
sp = json.load(open(f"{ROOT}/posterior/split.json")); f = h5py.File(f"{ROOT}/measurement/spectra_toy.h5", "r")
R = dict(np.load(f"{ROOT}/posterior/t2_2/traincache3.npz")); tr = np.array(sorted(sp["train"])); k = len(R["y"]) // len(tr); assert k * len(tr) == len(R["y"])
fc = f"{HERE}/feat_train.npz"
if os.path.exists(fc): F = dict(np.load(fc))
else:
    c = np.tile(f["cooling_h"][:][tr], k); pas = np.tile(f["pass_index"][:][tr], k)
    n137, n134 = P.ml_cs137(R["counts"], "hpge", c, nb=1024, return_cs134=True)
    F = dict(n137=n137, n134=n134, pas=pas); np.savez(fc, **F)
print("features", time.time() - t0, flush=True)
R0 = float(torch.load(f"{ROOT}/posterior/t2_1_model_v2.pt")["R0"])
Z = scalars(F["n137"], F["n134"], F["pas"], R["sm"], R["live"], R["cs"], R0)
X, N = preprocess3(R["counts"], R["sm"], R["live"], R["cs"]); S = R["sm"].astype(np.float32); Y = (R["y"] / Y_SCALE).astype(np.float32)
def bk(q): return int(hashlib.sha256(f"v{q}".encode()).hexdigest()[:8], 16) % 100
isval = np.array([bk(int(q)) < 12 for q in R["key"]])
T = lambda a: torch.from_numpy(np.ascontiguousarray(a))
tt = [T(a[~isval]) for a in (X, S, N, Z, Y)]; vv = [T(a[isval]) for a in (X, S, N, Z, Y)]
m = Hybrid(); npar = sum(p.numel() for p in m.parameters()); print("params", npar, "fit", len(tt[4]), "val", len(vv[4]), flush=True)
opt = torch.optim.Adam(m.parameters(), 2e-3); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, EP)
def nll(mu, lv, y): return (0.5 * (lv + (y - mu) ** 2 * torch.exp(-lv))).mean()
best = (1e9, None, 0); log = []; t1 = time.time()
for ep in range(EP):
    m.train(); perm = torch.randperm(len(tt[4]))
    for i in range(0, len(perm), 128):
        j = perm[i:i + 128]; mu, lv = m(tt[0][j], tt[1][j], tt[2][j], tt[3][j]); loss = nll(mu, lv, tt[4][j])
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 5.0); opt.step()
    sched.step(); m.eval()
    with torch.no_grad(): v = nll(*m(*vv[:4]), vv[4]).item()
    log.append(v)
    if v < best[0]: best = (v, {q: x.clone() for q, x in m.state_dict().items()}, ep)
    print(f"ep {ep} val_nll {v:.4f} t {time.time()-t1:.0f}s", flush=True)
m.load_state_dict(best[1]); torch.save(m.state_dict(), f"{HERE}/model.pt")
json.dump(dict(params=npar, R0=R0, k_aug=k, train_seconds=time.time() - t1, total_seconds=time.time() - t0, best_epoch=best[2], best_val_nll_scaled=best[0],
               epochs_run=len(log), n_fit=int(len(tt[4])), n_val=int(len(vv[4])), val_curve=log), open(f"{HERE}/train_info.json", "w"))
print("done", time.time() - t0)
