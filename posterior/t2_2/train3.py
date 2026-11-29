import json, time, hashlib, os, sys
import h5py, numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from common3 import *
torch.set_num_threads(2); torch.manual_seed(3303); np.random.seed(3303)
K_AUG, SEED, EP = 6, 3303, 30
t0 = time.time()
sp = json.load(open(f"{ROOT}/posterior/split.json")); f = h5py.File(f"{ROOT}/measurement/spectra_toy.h5", "r")
cache = f"{HERE}/traincache3.npz"
if os.path.exists(cache):
    R = dict(np.load(cache))
else:
    G.init_omega(); tr = np.array(sorted(sp["train"])); rng = np.random.default_rng(SEED)
    b, c, cs = f["burnup_true"][:][tr], f["cooling_h"][:][tr], f["count_s"][:][tr]
    key = f["run_id"][:][tr].astype(np.int64) * 100000 + f["pebble_id"][:][tr]; uk, inv = np.unique(key, return_inverse=True)
    bg = G.default_background_cps("hpge"); om = G.OMEGA["hpge"]; out = {k: [] for k in ("counts", "live", "cs", "sm", "y", "key")}
    for k in range(K_AUG):
        s = rng.uniform(0.85, 1.15, len(uk))[inv]; sm = s * (1 + rng.normal(0, 0.02, len(uk)))[inv]
        cnt = np.empty((len(tr), 1024), np.int32); live = np.empty(len(tr))
        for i in range(len(tr)):
            mu, _, _, lv = G.mu_nb(b[i], c[i], s[i], bg, cs[i], "hpge", 1024, om)
            cnt[i] = rng.poisson(mu); live[i] = lv
        for kk, v in zip(out, (cnt, live, cs, sm, b, key)): out[kk].append(v)
        print("regen", k, time.time() - t0, flush=True)
    R = {k: np.concatenate(v) for k, v in out.items()}; np.savez(cache, **R)
X, N = preprocess3(R["counts"], R["sm"], R["live"], R["cs"]); S = R["sm"].astype(np.float32); Y = (R["y"] / Y_SCALE).astype(np.float32)
def bk(k): return int(hashlib.sha256(f"v{k}".encode()).hexdigest()[:8], 16) % 100
isval = np.array([bk(int(k)) < 12 for k in R["key"]])
T = lambda a: torch.from_numpy(np.ascontiguousarray(a))
Xt, St, Nt, yt = map(T, (X[~isval], S[~isval], N[~isval], Y[~isval])); Xv, Sv, Nv, yv = map(T, (X[isval], S[isval], N[isval], Y[isval]))
print("fit", len(yt), "val", len(yv), flush=True)
m = CNN(); npar = sum(p.numel() for p in m.parameters()); print("params", npar, flush=True)
opt = torch.optim.Adam(m.parameters(), 2e-3); sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, EP)
def nll(mu, lv, y): return (0.5 * (lv + (y - mu) ** 2 * torch.exp(-lv))).mean()
best = (1e9, None, 0); log = []; t1 = time.time(); gen_s = t1 - t0
for ep in range(EP):
    m.train(); perm = torch.randperm(len(yt))
    for i in range(0, len(perm), 128):
        j = perm[i:i + 128]; mu, lv = m(Xt[j], St[j], Nt[j]); loss = nll(mu, lv, yt[j])
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 5.0); opt.step()
    sched.step(); m.eval()
    with torch.no_grad(): v = nll(*m(Xv, Sv, Nv), yv).item()
    log.append(v)
    if v < best[0]: best = (v, {k: x.clone() for k, x in m.state_dict().items()}, ep)
    print(f"ep {ep} val_nll {v:.4f} t {time.time()-t1:.0f}s", flush=True)
    if time.time() - t0 > 38 * 60: print("time cap"); break
m.load_state_dict(best[1]); torch.save(m.state_dict(), f"{HERE}/model3.pt")
json.dump(dict(params=npar, pool_len=POOL_LEN, k_aug=K_AUG, gen_seconds=gen_s, train_seconds=time.time() - t1, total_seconds=time.time() - t0, best_epoch=best[2],
               best_val_nll_scaled=best[0], epochs_run=len(log), n_fit=int(len(yt)), n_val=int(len(yv)), val_curve=log), open(f"{HERE}/train_info3.json", "w"))
print("done", time.time() - t0)
