"""TH.3 C-sim cross-check on 3 fault sets. Run: PATH=/c/pn52v/shim:$PATH /c/pn52v/Scripts/python csim.py
Weights with flipped bits are dequantised to float (exactly representable in ap_fixed<12,4>) and pushed through hls4ml as in T5.2."""
import json, os, sys, time
import numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "..", "t5_2", "hls_sweep.py")).read()
pre = src.split("W = np.load")[0].replace("HERE = os.path.dirname(os.path.abspath(__file__))", "HERE = r'%s'" % os.path.join(HERE, "..", "t5_2")).replace('os.makedirs(os.path.join(HERE, "preds"), exist_ok=True)', "")
pre = pre.replace('"logs", "T5.2"', '"logs", "TH.3"'); os.makedirs(os.path.join(HERE, "..", "..", "logs", "TH.3"), exist_ok=True)
exec(pre)  # imports hls4ml, patches FPGABackend.compile (log path under logs/T5.2)
from emu import *
import hls4ml
T = "ap_fixed<12,4,AP_RND,AP_SAT>"
fx = Fx(12, 4)
params = load_weights(fx)
D = np.load(os.path.join(T52, "heldout_inputs.npz"))
Z = np.ascontiguousarray(D["Z"].astype(np.float32))
rng = np.random.default_rng(20261104)
NB = n_params(params) * fx.W
res = []
for tag, k in (("a", 1), ("b", 8), ("c", 128)):
    g = rng.choice(NB, size=k, replace=False)
    fp = flip(fx, params, g // fx.W, g % fx.W)
    mu_e, lv_e = forward(fx, fp, Z.astype(np.float64))
    names = ["net_0", "net_2", "net_4"]
    sd = {}
    for n, (w, b) in zip(names, fp):
        sd[f"net.{n[-1]}.weight"] = torch.tensor((w.T / (1 << fx.F)).astype(np.float32))
        sd[f"net.{n[-1]}.bias"] = torch.tensor((b / (1 << fx.F)).astype(np.float32))
    class Net(torch.nn.Module):
        def __init__(s):
            super().__init__()
            s.net = torch.nn.Sequential(torch.nn.Linear(3, 64), torch.nn.ReLU(), torch.nn.Linear(64, 64), torch.nn.ReLU(), torch.nn.Linear(64, 2))
        def forward(s, x): return s.net(x)
    net = Net(); net.load_state_dict(sd); net.eval()
    cfg = hls4ml.utils.config_from_pytorch_model(net, input_shape=(3,), granularity="model", backend="Vivado", default_precision=T, default_reuse_factor=1)
    cfg["Model"]["Strategy"] = "Latency"; cfg["Model"]["ReuseFactor"] = 1
    cfg["Model"]["Precision"] = {"default": T, "weight": T, "bias": T, "result": T, "accum": T}
    m = hls4ml.converters.convert_from_pytorch_model(net, input_shape=[None, 3], hls_config=cfg, output_dir=os.path.join(PRJ, "th3_" + tag),
                                                     backend="Vivado", io_type="io_parallel", part="xcku5p-ffvb676-2-e", project_name="pn", clock_period=5)
    m.compile()
    y = np.asarray(m.predict(Z)).reshape(len(Z), 2).astype(np.float64)
    r = {"set": tag, "k": k, "max_abs_mu_diff": float(np.abs(y[:, 0] - mu_e).max()), "max_abs_lv_diff": float(np.abs(y[:, 1] - lv_e).max()),
         "n_mismatch": int(np.sum((y[:, 0] != mu_e) | (y[:, 1] != lv_e)))}
    res.append(r); print(r, flush=True)
json.dump({"fault_set_seed": 20261104, "hls4ml_minor": 1.3, "built": True, "type": T, "hls4ml": hls4ml.__version__, "sets": res}, open(os.path.join(HERE, "csim_check.json"), "w"), indent=1)
