"""Small shared helpers for the demo notebooks in demos/.

Only glue lives here: putting the repository root on sys.path, a plotting style, loading the committed T2.1
checkpoint, and a single-stream CUSUM trace for plotting. All modelling code is imported from the repository
packages (posterior/, monitoring/, hardware/).
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# Categorical colours, used in this fixed order across all demos.
BLUE, ORANGE, AQUA, YELLOW, GREY = "#257de0", "#f47230", "#00b894", "#f2a600", "#666666"


def path(*parts):
    """Absolute path of a file in the repository."""
    return os.path.join(ROOT, *parts)


def style():
    """Quiet matplotlib defaults: light grid, no top/right spines, readable sizes."""
    import matplotlib as mpl
    mpl.rcParams.update({
        "figure.dpi": 90, "savefig.dpi": 90, "figure.figsize": (7.5, 4.2),
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
        "axes.edgecolor": GREY, "axes.labelcolor": "#191919", "xtick.color": GREY, "ytick.color": GREY,
        "axes.titlesize": 11, "axes.labelsize": 10, "legend.fontsize": 9, "legend.frameon": False,
        "lines.linewidth": 2.0,
    })


def load_t21_v2():
    """Load the committed T2.1 attempt-2 posterior MLP (posterior/t2_1_model_v2.pt).

    Rebuilds the 6-w-w-w-2 SiLU network exactly as posterior/t2_1_eval_v2.py and posterior/t3_1/run.py do.
    Returns (model, R0) where R0 is the rate scale stored in the checkpoint and needed by feats2.
    """
    import torch
    ck = torch.load(path("posterior", "t2_1_model_v2.pt"))
    w = ck["width"]
    m = torch.nn.Sequential(torch.nn.Linear(6, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(),
                            torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, 2))
    m.load_state_dict(ck["sd"])
    m.eval()
    return m, float(ck["R0"])


def cusum_trace(M, k, h, n, onset, offset, rng):
    """One two-sided CUSUM stream of n pebbles for plotting, using the T6.1 model M (monitoring.t6_1.sim.Model).

    Follows monitoring/t6_1/sim.py: the stream starts at a check-source reading s_meas = 1 + N(0, 0.02); from pebble
    index `onset` on, the true sensitivity is 1 + offset. An alarm resets both sums and takes a fresh check-source
    reading (which, after the onset, measures the shifted sensitivity). Returns (c_plus, c_minus, alarm_indices).
    """
    from monitoring.t6_1.sim import SIGMA_S
    cp = cm = 0.0
    s_meas = 1.0 + SIGMA_S * rng.normal()
    CP, CM, alarms = np.zeros(n), np.zeros(n), []
    for t in range(n):
        s_true = 1.0 + offset if t >= onset else 1.0
        idx = M.st[rng.integers(0, len(M.st), 1)]
        z = float(M.z(idx, s_true, s_meas, rng)[0])
        cp = max(0.0, cp + z - k)
        cm = max(0.0, cm - z - k)
        CP[t], CM[t] = cp, cm
        if cp > h or cm > h:
            alarms.append(t)
            cp = cm = 0.0
            s_meas = s_true * (1.0 + SIGMA_S * rng.normal())
    return CP, CM, np.array(alarms, dtype=int)
