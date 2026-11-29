"""Format constants quoted in REPORT.md, derived from the fixed-point types (not typed as results).  python constants.py"""
import json
import os

from scipy.stats import norm

W, I = 12, 4                      # ap_fixed<12,4,AP_RND,AP_SAT>, the TH.3 type
FW, FI = 10, 4                    # ap_fixed<10,4,AP_RND,AP_SAT>, T5.2's first failing RND/SAT width
out = {"type_bits": [W, I], "first_failing_type_bits": [FW, FI], "sign_bit": W - 1,
       "integer_bits": [W - I, W - 2], "n_nonsign_integer_bits": I - 1, "fraction_bits": [0, W - I - 1],
       "z_90_two_sided": float(norm.ppf(0.95)), "model_layers": [3, 64, 64, 2]}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "constants.json"), "w"), indent=1)
print(out)
