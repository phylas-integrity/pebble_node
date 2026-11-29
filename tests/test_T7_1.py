"""T7.1 acceptance: timing.md present with measured 10k run + 20k/50k projections + Vast recommendation; numbers traceable."""
import json, os
from tools.orphans import orphans

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, "results", "T7.1.json"), encoding="utf8"))
MD = open(os.path.join(ROOT, "dem", "timing.md"), encoding="utf8").read()
# numbers quoted from pebble_twin/yade_demo/results.md (thread scaling), the brief and the cited run parameters
QUOTED = "10000 20000 50000 34.5 29.3 26.1 30.0 3,500 3500 875 2000 20k 50k 10k 0.06 0.09 7200 1.2 2 2.0 4 6 8 16 32 64 5 95 0.4 0.5 1 3 AMR.621.317 621.317 3.2 2022 2 h 90 50"


def test_json_basics():
    assert J["task"] == "T7.1" and J["scale"] == "toy"
    assert "—" not in MD


def test_timing_md_content():
    for k in ("20000", "50000", "Vast.ai", "Residence"):
        assert k in MD


def test_numbers_traceable():
    assert not orphans(MD, [os.path.join(ROOT, "results", "T7.1.json")], allowed_texts=[QUOTED])


def test_acceptance_matches_reality():
    # acceptance may only pass when a measured 10k run exists
    if J["acceptance"]["passed"]:
        assert J["measured_10k"] is not None
    else:
        assert J.get("blocked") or J["acceptance"]["reason"]


def test_measured_fields():
    m = J["measured_10k"]
    assert m is not None and J["acceptance"]["measured_run"] is True
    for k in ("settle_wall_s", "wall_per_flow_sim_s", "wall_per_pass_equivalent_s", "stopping_rule", "jammed", "caps_lifted_at_wall_s",
              "wall_active_s", "rtd", "projection_from_measured", "ram_docker_stats_sample"):
        assert k in m
    assert m["caps_lifted_at_wall_s"] == 4667 and "2 h" in m["caps_note"]
    for k in ("N20000_spec_6passes_h", "N20000_phys_6passes_h", "N50000_spec_6passes_h", "N50000_phys_6passes_h"):
        assert m["projection_from_measured"][k] > 0
    assert "ks_D" in m["rtd"]["1"]
