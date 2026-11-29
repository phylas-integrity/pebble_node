import json

from tools.orphans import orphans


def test_harness_flags_untraced_and_passes_traced(tmp_path):
    p = tmp_path / "r.json"
    p.write_text(json.dumps({"cov90": 0.88893, "n": 8896}))
    assert orphans("coverage 88.9% over 8,896 passes", [p]) == []
    assert orphans("coverage 91.0%", [p]) == ["91.0"]
    assert orphans("Nabielek +-6.5%", [p], allowed_texts=["Nabielek 2020: 6.5%"]) == []
