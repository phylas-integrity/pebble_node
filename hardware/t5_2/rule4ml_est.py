"""T5.2 optional: rule4ml resource/latency prediction (a trained regressor, NOT synthesis)."""
import json, os, sys
import numpy as np
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
import keras
from rule4ml.models.wrappers import MultiModelWrapper

HERE = os.path.dirname(os.path.abspath(__file__))
W = np.load(os.path.join(HERE, "weights.npz"))
m = keras.Sequential([keras.layers.Input((3,)), keras.layers.Dense(64, activation="relu"), keras.layers.Dense(64, activation="relu"), keras.layers.Dense(2)])
m.set_weights([W["net_0_weight"].T, W["net_0_bias"], W["net_2_weight"].T, W["net_2_bias"], W["net_4_weight"].T, W["net_4_bias"]])
wr = MultiModelWrapper()
wr.load_default_models()
cfgs = [{"model": {"strategy": "Latency", "precision": f"ap_fixed<{t},{i}>", "reuse_factor": 1}, "board": "pynq-z2"}
        for t, i in [(16, 6), (12, 4), (10, 4), (8, 3), (6, 2)]]
df = wr.predict(m, hls_configs=cfgs, round_digits=2)
df.to_csv(os.path.join(HERE, "rule4ml_raw.csv"))
print(df.T.to_string())
