"""TH.1a: the benchmark ratio must be in [0.5, 2]; station results exist only if it passed; every dose has a rel_err; JSON has scale."""
import json
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hardware_env', 'th1a')
J = lambda n: json.load(open(os.path.join(HERE, n)))


def test_benchmark_ratio_in_band():
    b = J('benchmark.json')
    assert b['scale'] == 'toy'
    assert 0.5 <= b['gate_result']['ratio_to_S5'] <= 2.0, 'ornl_benchmark outside [0.5, 2] of S5: stop condition'


def test_station_results_only_if_benchmark_passed():
    b, r = J('benchmark.json'), J('results_TH_1a.json')
    assert 'scale' in r
    if not b['gate_passed']:
        assert r['station'] is None and r['station_cases_run'] is False


def test_every_dose_has_rel_err():
    r = J('results_TH_1a.json')
    st = r.get('station') or {}
    for k, v in (st.get('tallies') or {}).items():
        for key in ('si_dose_Gy_per_h', 'air_kerma_Gy_per_h'):
            assert 'rel_err' in v[key], (k, key)
