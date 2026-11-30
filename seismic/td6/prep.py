"""TD.6 step 1: freeze the seismic model weights and the two evaluation sets into npz (reads seismic_toy read only)."""
import os, sys
import numpy as np, torch
ST = os.environ.get("SEISMIC_TOY_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "seismic_toy"))
sys.path[:0] = [os.path.join(ST, "sim")]
def _load_seismic_amortized(st):
    import importlib.util
    spec = importlib.util.spec_from_file_location("seismic_amortized", os.path.join(st, "ml", "seismic_amortized.py"))
    m = sys.modules.get("seismic_amortized")
    if m is None:
        m = importlib.util.module_from_spec(spec)
        sys.modules["seismic_amortized"] = m
        spec.loader.exec_module(m)
    return m
A = _load_seismic_amortized(ST)
HERE = os.path.dirname(os.path.abspath(__file__))
sd = torch.load(os.path.join(ST, "ml", "model.pt"))
np.savez(os.path.join(HERE, "weights.npz"), **{"net_" + k.replace(".", "_"): v.numpy() for k, v in sd.items()})
m = A.make_model(23); m.load_state_dict(sd); m.eval()
Xi, yi, ji = A.load("test_in"); Xo, yo, jo = A.load("test_ood")
odd = np.arange(1, 500, 2)
X = np.concatenate([Xi[odd], Xo]); y = np.concatenate([yi[odd], yo]); j = np.concatenate([ji[odd], jo])
with torch.no_grad():
    o = m(torch.from_numpy(X)).numpy()
np.savez(os.path.join(HERE, "heldout_inputs.npz"), X=X, y=y, j=j, mu_f32=o[:, 0], lv_f32=o[:, 1], n_in=250, n_ood=500)
print(X.shape, o[:3])
