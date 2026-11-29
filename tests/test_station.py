"""Consistency tests for hardware_env/station (lane ST.1).
(a) every number in the drawing dimension texts is in params.yaml; (b) every params entry has a source tag;
(c) OpenMC geometry matches params within 0.1 mm; (d) the smoke run (OpenMC in docker, 1e5 photons) exits 0 within 180 s.
OpenMC is not installable on Windows: (c) and (d) run it in docker (image openmc/openmc, container names pn-st2*).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

ST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hardware_env", "station")
sys.path.insert(0, ST)
from station_params import Params, TAG_RE, check_derived_consistent  # noqa: E402

P = Params()


def _docker(name, cmd, timeout):
    if shutil.which("docker") is None:
        pytest.fail("docker is not available: the OpenMC checks need docker (image openmc/openmc)")
    sh = os.path.join(ST, "run_openmc.sh")
    bash = r"C:\Program Files\Git\bin\bash.exe"
    if not os.path.exists(bash):
        bash = shutil.which("bash")
    return subprocess.run([bash, sh, name, cmd], capture_output=True, text=True, timeout=timeout)


def test_b_every_param_has_source_tag():
    assert not check_derived_consistent(), "derived block of params.yaml is stale: run python station_params.py --write"
    for k, e in P.entries.items():
        assert set(e) >= {"value", "unit", "source", "note"} or k in P.raw["derived"], k
        assert TAG_RE.match(str(e["source"])), f"{k}: bad source tag {e['source']!r}"
    assert P.tag("source_detector") == "ASSUMED"


def _svg_texts(path):
    root = ET.parse(path).getroot()
    out = []
    for t in root.iter("{http://www.w3.org/2000/svg}text"):
        out.append("".join(t.itertext()))
    return out


def test_a_drawing_dimensions_in_params():
    known = {round(abs(x), 6) for x in P.values()}
    n = 0
    for fn in ("station_A3.svg", "station_A3_s2.svg"):
        texts = _svg_texts(os.path.join(ST, fn))
        for t in texts:
            if not re.search(r"\[(S[1-8]|ASSUMED)", t):
                continue
            body = re.sub(r"\[[^\]]*\]", "", t)
            for num in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?", body):
                n += 1
                val = abs(float(num))
                # 'pole bore' etc. carry units; plain numbers must be known params (absolute value: signs are directions)
                assert round(val, 6) in known, f"{num!r} in drawing text {t!r} is not in params.yaml"
    assert n > 40
    # untagged numbers: every dimension text must carry a tag
    for t in _svg_texts(os.path.join(ST, "station_A3.svg")):
        if re.search(r"\d\s*mm\b", t):
            assert re.search(r"\[(S[1-8]|ASSUMED)", t) or "scale" in t or "1:" in t or "sha256" in t or "Sheet" in t or "dimensions in mm" in t, f"untagged dimension text: {t!r}"


# title-block lines that carry non-dimension numbers (date, revision, hash, parameter counts)
NON_DIMENSION = re.compile(r"^(Date: |params\.yaml sha256|Input parameters: )")


def test_a_every_number_on_all_sheets_is_a_param():
    """conductor addition: all three sheets (incl. the sheet-3 table), every number in every text, not only tagged texts."""
    known = {round(abs(x), 6) for x in P.values()}
    bad = []
    for fn in ("station_A3.svg", "station_A3_s2.svg", "station_A3_s3.svg"):
        for t in _svg_texts(os.path.join(ST, fn)):
            if NON_DIMENSION.match(t.strip()):
                continue
            body = re.sub(r"\[[^\]]*\]", "", t)
            bad += [(fn, t) for num in re.findall(r"(?<![\w.:])-?\d+(?:\.\d+)?(?![\w:])", body)
                    if round(abs(float(num)), 6) not in known]
    assert not bad, bad[:10]


@pytest.fixture(scope="module")
def xml_dir():
    r = _docker("test_gen", "python3 openmc_station.py --variant station --out xml/station", 170)
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
    return os.path.join(ST, "xml", "station")


def test_c_openmc_geometry_matches_params(xml_dir):
    root = ET.parse(os.path.join(xml_dir, "geometry.xml")).getroot()
    surf = [(s.get("type"), s.get("coeffs").split()) for s in root.iter("surface")]
    xp = sorted(float(c[0]) * 10 for t, c in surf if t == "x-plane")
    xc = sorted({float(c[2]) * 10 if len(c) > 2 else float(c[0]) * 10 for t, c in surf if t == "x-cylinder"})
    zc = sorted({float(c[2]) * 10 if len(c) > 2 else float(c[0]) * 10 for t, c in surf if t == "z-cylinder"})
    tol = 0.1
    has = lambda lst, val: any(abs(a - val) <= tol for a in lst)
    v = P.v
    assert has(zc, v("chute_id") / 2), "chute ID"
    assert has(zc, v("turntable_bore") / 2)
    assert has(xc, v("throat_dia") / 2), "throat"
    assert has(xc, v("crystal_dia") / 2), "crystal diameter"
    # Pb thickness: outer radius - cavity radius, and plate thickness from planes
    assert has(xc, v("pb_cavity_radius")) and has(xc, v("pb_cavity_radius") + v("pb_wall")), "Pb thickness"
    # collimator length: planes at x_flange_back and x_coll_end
    assert has(xp, v("x_flange_back")) and has(xp, v("x_flange_back") + v("coll_length")), "collimator length"
    # cell bounding boxes
    bb = json.load(open(os.path.join(xml_dir, "cells_bbox.json")))["bbox_mm"]
    w = bb["collimator_W"]
    assert abs((w["upper_mm"][0] - w["lower_mm"][0]) - v("coll_length")) <= tol
    th = bb["coll_throat"]
    assert abs((th["upper_mm"][1] - th["lower_mm"][1]) - v("throat_dia")) <= tol
    ge = bb["ge_crystal"]
    assert abs((ge["upper_mm"][1] - ge["lower_mm"][1]) - v("crystal_dia")) <= tol
    pb = bb["pb_shell"]
    assert abs((pb["upper_mm"][1] - pb["lower_mm"][1]) / 2 - (v("pb_cavity_radius") + v("pb_wall"))) <= tol
    # ST.2: P4b tally sphere and its 3 mm steel cabinet in the BUMS room, 1.5 m on the axis behind the Pb chamber
    tb = bb["tally_P4b"]
    assert abs((tb["upper_mm"][0] + tb["lower_mm"][0]) / 2 - v("p4b_distance")) <= tol
    assert abs((tb["upper_mm"][0] - tb["lower_mm"][0]) / 2 - v("tally_radius")) <= tol
    assert abs((tb["upper_mm"][1] + tb["lower_mm"][1]) / 2) <= tol and abs((tb["upper_mm"][2] + tb["lower_mm"][2]) / 2) <= tol
    cb = bb["cabinet_P4b_steel"]
    assert abs((cb["upper_mm"][0] - cb["lower_mm"][0]) - v("cabinet_size")) <= tol
    assert cb["lower_mm"][0] > v("x_pb_back") and cb["upper_mm"][0] < v("bums_x_max"), "P4b cabinet must be behind the Pb chamber inside the BUMS room"
    assert v("p4b_distance") > v("x_pb_back")
    tub = bb["tube_steel_up"]
    assert abs((tub["upper_mm"][0] - tub["lower_mm"][0]) / 2 - v("chute_outer_radius")) <= tol
    assert abs((tub["upper_mm"][0] - tub["lower_mm"][0]) / 2 - v("chute_id") / 2 - v("chute_wall")) <= tol


def test_d_smoke_run_exits_zero(xml_dir):
    import time
    t0 = time.time()
    r = _docker("test_smoke", "python3 openmc_station.py --variant station --out xml/station --run --no-debug", 180)
    dt = time.time() - t0
    assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
    assert dt <= 180
    d = json.load(open(os.path.join(xml_dir, "smoke_flux.json")))
    for k in ("P1", "P2", "P3", "P4_equipment_room", "P4b", "P5"):
        assert d[k]["fluence_per_src_cm2"] >= 0


def test_e_los_audit_and_source_check_documents():
    la = open(os.path.join(ST, "los_audit.md"), encoding="utf-8").read()
    assert "Definition of \"unshielded sight\"" in la
    for k in ("P1", "P2", "P3", "P4_equipment_room", "P4b", "P5"):
        assert f"### {k}" in la, k
    assert la.count("-> P4b**") == 8 and la.count("-> P4_equipment_room**") == 8
    sc = open(os.path.join(ST, "source_check.md"), encoding="utf-8").read()
    assert "bums_report.md" in sc and "mismatch" in sc and "not verifiable" in sc and "match" in sc
    assert P.tag("queue_pitch") == "ASSUMED", "queue_pitch was a source-check mismatch and is tagged ASSUMED"
    assert P.tag("p4b_distance") == "ASSUMED"


def _J(name):
    return json.load(open(os.path.join(ST, name)))


def test_f_mux_table_traced_to_materials_md():
    """ST.2b A1: every mu_i = XCOM mu/rho (no coherent) x density; densities and mass fractions equal materials.md; mux_audit uses the same mu_i."""
    xc, mx = _J("xcom_table.json"), _J("mux_audit.json")
    md = open(os.path.join(ST, "materials.md"), encoding="utf-8").read()
    la = open(os.path.join(ST, "los_audit.md"), encoding="utf-8").read()
    dens_md = {"graphite": "1.75", "steel": "7.85", "tungsten": "19.3", "lead": "11.35", "aluminium": "2.70", "germanium": "5.32", "concrete": "2.30"}
    for m, v in xc["materials"].items():
        assert abs(v["mu_per_cm"] - v["mu_over_rho_cm2_g"] * v["density_g_cm3"]) <= 1e-12 * max(1.0, v["mu_per_cm"]), m
        assert abs(mx["mu_per_cm"][m] - v["mu_per_cm"]) <= 1e-12 * max(1.0, v["mu_per_cm"]), m
        if m in dens_md:
            assert dens_md[m] in md and abs(v["density_g_cm3"] - float(dens_md[m])) < 1e-9
            for el, w in v["mass_fractions"].items():
                assert abs(sum(v["mass_fractions"].values()) - v["mass_fraction_sum"]) < 1e-12
                if m in ("steel", "concrete"):
                    assert re.search(rf"{el} \.?0?{str(w)[str(w).find('.') + 1:]}", md.replace("0.", "."), re.I) or str(w) in md or f"{w:.3f}".lstrip("0") in md, (m, el, w)
        # mixture rule recomputed from the per-element XCOM numbers
        s = v["mass_fraction_sum"]
        if s:
            mr = sum(f / s * xc["elements"][e]["total_without_coherent_cm2_g"] for e, f in v["mass_fractions"].items())
            assert abs(mr - v["mu_over_rho_cm2_g"]) < 1e-12
        if v["density_g_cm3"]:
            assert f"| {m} | {v['mu_over_rho_cm2_g']:.5g} | {v['density_g_cm3']:g} | {v['mu_per_cm']:.5g} |" in la, m
    # materials.md is the cited source: its XCOM tables must carry the same numbers that the audit uses
    sec = md.split("## NIST XCOM attenuation")[1]
    assert "xcom3_1-t" in sec and "0.661657" in sec and "WITHOUT COHERENT" in sec
    for m, v in xc["materials"].items():
        row = re.search(rf"\| {m} \| ([0-9.e+-]+) \| ([0-9.e+-]+) \| ([0-9.e+-]+) \|", sec)
        assert row, m
        mr, rho, mu = (float(x) for x in row.groups())
        assert abs(mr * rho - mu) <= 1e-4 * max(mu, 1e-9) + 1e-9, m   # table is internally consistent
        assert abs(mu - mx["mu_per_cm"][m]) <= 1e-4 * max(mu, 1e-9) + 1e-9, m   # and equals the mu_i used on the rays
    for e, v in xc["elements"].items():
        assert re.search(rf"\| {e} \| {v['Z']} \| {v['total_without_coherent_cm2_g']:g} \|", sec), e
        assert v["total_without_coherent_cm2_g"] <= v["total_with_coherent_cm2_g"]
        assert f"| {e} | {v['Z']} | {v['total_without_coherent_cm2_g']:g} |" in la
        assert os.path.exists(os.path.join(ST, "refs", "xcom", f"Z{v['Z']}.html"))
    # every piece of every ray carries the table mu_i and mu_x is their sum; unshielded is mu_x < 1
    for r in mx["rays"]:
        assert abs(sum(d / 10.0 * m_ for _, _, d, m_ in r["pieces"]) - r["mu_x"]) < 1e-3 * max(1.0, r["mu_x"])
        assert r["unshielded"] == (r["mu_x"] < 1.0)
    assert len(mx["rays"]) == 48


def test_g_a2_ratio_json():
    """ST.2b A2: ratio = measured / predicted exp(-mu_x)/(4 pi r^2) (tally-sphere average); flags at <0.5 or >20; each flagged tally explained in STATION_LOG.md."""
    import math
    a2, mx = _J("a2_ratio.json"), _J("mux_audit.json")
    log = open(os.path.join(ST, "STATION_LOG.md"), encoding="utf-8").read()
    assert "A2" in log and "superseded" in log.lower()
    for k, r in a2["tallies"].items():
        u = mx["uncollided_measured_pebble"][k]
        assert abs(r["pred_centre_per_cm2"] - math.exp(-u["mu_x"]) / (4 * math.pi * (u["r_mm"] / 10.0) ** 2)) <= 1e-9 * r["pred_centre_per_cm2"]
        assert abs(r["ratio_1e6"] * r["pred_sphere_per_cm2"] - r["obs_1e6_per_cm2"]) <= 1e-9 * max(r["obs_1e6_per_cm2"], 1e-30)
        assert r["flag"] == (r["ratio_1e6"] < 0.5 or r["ratio_1e6"] > 20.0)
        if r["flag"]:
            assert k in log.split("## ST.2b")[-1], f"flagged tally {k} not explained in STATION_LOG.md"
    assert a2["tallies"]["P2"]["flag"] is False and abs(a2["tallies"]["P2"]["ratio_fullenergy_1e6"] - 1.0) < 0.1
    assert a2["tallies"]["P4_equipment_room"]["flag"] is False
    p = a2["p4_over_p1"]
    assert abs(p["observed_1e5"] - 75) < 1 and 25 < p["observed_1e6"] < 35


def test_h_los_audit_numbers_trace_to_json():
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from tools.orphan_numbers import orphans
    txt = open(os.path.join(ST, "los_audit.md"), encoding="utf-8").read()
    js = [os.path.join(ST, n) for n in ("mux_audit.json", "xcom_table.json", "mux_summary.json")]
    allowed = [open(os.path.join(ST, "materials.md"), encoding="utf-8").read()]
    bad = orphans(txt, js, allowed_texts=allowed)
    assert not bad, bad[:20]
