"""F2: pebble_twin's `amortized` (T5.1) and seismic_toy's `seismic_amortized` must coexist in one process."""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.dirname(ROOT)
ST_ML = os.path.join(BASE, "seismic_toy", "ml", "seismic_amortized.py")


def _seismic():
    m = sys.modules.get("seismic_amortized")
    if m is None:
        sys.path.insert(0, os.path.join(BASE, "seismic_toy", "sim"))
        spec = importlib.util.spec_from_file_location("seismic_amortized", ST_ML)
        m = importlib.util.module_from_spec(spec)
        sys.modules["seismic_amortized"] = m
        spec.loader.exec_module(m)
    return m


def test_two_amortized_modules_coexist():
    sys.path.insert(0, os.path.join(ROOT, "hardware", "t5_1"))
    import common  # noqa: F401  (puts pebble_twin/yade_demo/ml on sys.path, imports its amortized)
    import amortized as pebble
    seis = _seismic()
    assert pebble is not seis
    assert pebble.__name__ == "amortized" and seis.__name__ == "seismic_amortized"
    for a in ("MLP", "split_masks", "clopper"):
        assert hasattr(pebble, a)
    for a in ("make_model", "load", "predict", "Z90"):
        assert hasattr(seis, a)
    assert not hasattr(pebble, "make_model")
    assert not hasattr(seis, "MLP")
    assert os.path.normcase(pebble.__file__) != os.path.normcase(seis.__file__)
    assert sys.modules["amortized"] is pebble and sys.modules["seismic_amortized"] is seis
