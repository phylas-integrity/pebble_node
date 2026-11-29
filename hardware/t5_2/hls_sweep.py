"""T5.2 step 2: real hls4ml conversion of the v2 MLP at several ap_fixed widths + bit-accurate C simulation.

Run (Git Bash, with the g++ shim on PATH):  PATH=/c/pn52v/shim:$PATH /c/pn52v/Scripts/python hls_sweep.py
Input/output standardisation stays in float outside the HLS model (inputs arrive already standardised;
outputs are the raw (mu, log-variance) in standardised units).
"""
import ctypes, json, os, subprocess, sys, time
import numpy as np, torch
import hls4ml
from hls4ml.backends.fpga.fpga_backend import FPGABackend

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = r"C:\pn52v\prj"
os.makedirs(os.path.join(HERE, "preds"), exist_ok=True)
torch.set_num_threads(2)

def _compile(self, model):
    out = model.config.get_output_dir()
    # libc++ (zig) vs ap_types: the std::complex<ap_fixed> specialisation is ambiguous with libc++'s inline namespace.
    # It is unused by this MLP; stub it out in the generated copy (arithmetic headers are untouched).
    for f in ("ap_fixed_special.h", "ap_int_special.h"):
        open(os.path.join(out, "firmware", "ap_types", f), "w").write("// stubbed: std::complex specialisation not used")
    r = subprocess.run(["C:/Program Files/Git/bin/bash.exe", "build_lib.sh"], cwd=out, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    open(os.path.join(HERE, "..", "..", "logs", "T5.2", f"build_{os.path.basename(out)}.log"), "w").write(r.stdout)
    if r.returncode != 0:
        raise Exception("build failed: " + r.stdout[-1500:])
    return os.path.abspath(os.path.join(out, "firmware", f"{model.config.get_project_name()}-{model.config.get_config_value('Stamp')}.so"))
FPGABackend.compile = _compile

W = np.load(os.path.join(HERE, "weights.npz"))
class Net(torch.nn.Module):
    def __init__(s):
        super().__init__()
        s.net = torch.nn.Sequential(torch.nn.Linear(3, 64), torch.nn.ReLU(), torch.nn.Linear(64, 64), torch.nn.ReLU(), torch.nn.Linear(64, 2))
    def forward(s, x): return s.net(x)
net = Net()
sd = {"net.0.weight": W["net_0_weight"], "net.0.bias": W["net_0_bias"], "net.2.weight": W["net_2_weight"],
      "net.2.bias": W["net_2_bias"], "net.4.weight": W["net_4_weight"], "net.4.bias": W["net_4_bias"]}
net.load_state_dict({k: torch.tensor(v) for k, v in sd.items()}); net.eval()
D = np.load(os.path.join(HERE, "heldout_inputs.npz"))
Z = np.ascontiguousarray(D["Z"].astype(np.float32))
with torch.no_grad():
    ref = net(torch.tensor(Z)).numpy()
assert np.allclose(ref[:, 0], D["mu_f32"], atol=1e-5)

# (tag, type string). Primary sweep = ap_fixed defaults (AP_TRN, AP_WRAP). Secondary = AP_RND, AP_SAT.
WIDTHS = [(16, 6), (12, 4), (10, 4), (8, 3), (6, 2)]
jobs = [("ref_wide_32_12", "ap_fixed<32,12>")]
jobs += [(f"w{t}_{i}_trn_wrap", f"ap_fixed<{t},{i}>") for t, i in WIDTHS]
jobs += [(f"w{t}_{i}_rnd_sat", f"ap_fixed<{t},{i},AP_RND,AP_SAT>") for t, i in WIDTHS]
# supplementary (outside the five-width brief): wider plain ap_fixed to locate where AP_TRN/AP_WRAP calibration recovers
EXTRA = [(14, 6), (18, 6), (20, 6), (24, 6)]
jobs += [(f"x{t}_{i}_trn_wrap", f"ap_fixed<{t},{i}>") for t, i in EXTRA]
only = sys.argv[1:]
info = {"hls4ml": hls4ml.__version__, "backend": "Vivado", "io_type": "io_parallel", "strategy": "Latency",
        "reuse_factor": 1, "frontend": "pytorch", "variants": {}}
for tag, T in jobs:
    if only and tag not in only: continue
    t0 = time.time()
    cfg = hls4ml.utils.config_from_pytorch_model(net, input_shape=(3,), granularity="model", backend="Vivado",
                                                 default_precision=T, default_reuse_factor=1)
    cfg["Model"]["Strategy"] = "Latency"
    cfg["Model"]["ReuseFactor"] = 1
    cfg["Model"]["Precision"] = {"default": T, "weight": T, "bias": T, "result": T, "accum": T}
    out = os.path.join(PRJ, tag)
    m = hls4ml.converters.convert_from_pytorch_model(net, input_shape=[None, 3], hls_config=cfg, output_dir=out,
                                                     backend="Vivado", io_type="io_parallel", part="xcku5p-ffvb676-2-e",
                                                     project_name="pn", clock_period=5)
    m.compile()
    pr = {}
    for l in m.get_layers():
        pr[l.name] = {"class": l.class_name, "out": str(l.get_output_variable().type.precision),
                      **{k: str(v.type.precision) for k, v in l.weights.items()}, **({"accum": str(l.get_attr("accum_t").precision)} if l.get_attr("accum_t") is not None else {})}
    y = np.asarray(m.predict(Z)).reshape(len(Z), 2).astype(np.float64)
    np.savez_compressed(os.path.join(HERE, "preds", tag + ".npz"), mu=y[:, 0], lv=y[:, 1], type=T)
    info["variants"][tag] = {"type": T, "layer_precisions": pr, "wall_s": time.time() - t0,
                             "max_abs_mu_diff_vs_f32": float(np.abs(y[:, 0] - ref[:, 0]).max())}
    print(tag, T, f"{time.time()-t0:.1f}s", "max|dmu|", info["variants"][tag]["max_abs_mu_diff_vs_f32"], flush=True)
    del m
p = os.path.join(HERE, "hls_run_info%s.json" % ("_" + "_".join(only) if only else ""))
json.dump(info, open(p, "w"), indent=1)
