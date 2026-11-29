"""R3.2 acceptance: every Table-1 ratio sim/paper in [0.7, 1.4] or carrying a cited setup difference.
This test FAILS while R3.2 fails (verdict starts with 'failed'); it is not loosened."""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, 'measurement', 'r3_2')
CSV = os.path.join(H, 'table1_compare.csv')
JS = os.path.join(H, 'results_R3_2.json')
LO, HI = 0.7, 1.4


def test_compare_csv_exists_and_has_columns():
    assert os.path.exists(CSV)
    rows = list(csv.DictReader(open(CSV, encoding='utf-8')))
    assert len(rows) == 5
    for c in ('line', 'energy_keV', 'paper_counts', 'sim_before', 'ratio_before', 'sim_after', 'ratio_after', 'in_band', 'setup_difference_citation'):
        assert c in rows[0]


def test_results_json_has_scale():
    J = json.load(open(JS))
    assert J['scale'] == 'toy'
    assert J['verdict'].startswith('passed') or J['verdict'].startswith('failed: ')


def test_ACCEPT_every_row_in_band_or_cited():
    rows = list(csv.DictReader(open(CSV, encoding='utf-8')))
    bad = []
    for r in rows:
        ok = LO <= float(r['ratio_after']) <= HI
        assert (r['in_band'] == 'True') == ok, r['line']
        if not ok and not r['setup_difference_citation'].strip():
            bad.append((r['line'], float(r['ratio_after'])))
    assert not bad, 'R3.2 failed, ratios outside [%s, %s] without a cited setup difference: %s' % (LO, HI, bad)
    assert json.load(open(JS))['verdict'] == 'passed'
