"""Shared loader for params.yaml: parameters, derived stack positions, hash.

Both station_drawing.py and openmc_station.py import this. Nothing numeric is typed
anywhere else. Derived values are computed here and written to the `derived:` block of
params.yaml by `python station_params.py --write` (tag: union of input tags).
"""
import hashlib
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS_PATH = os.path.join(HERE, "params.yaml")
TAG_RE = re.compile(r"^(S[1-8]|ASSUMED)(\+(S[1-8]|ASSUMED))*$")


def params_hash(path=PARAMS_PATH, n=12):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:n]


def load_raw(path=PARAMS_PATH):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def merge_tags(*tags):
    out = []
    for t in tags:
        for s in t.split("+"):
            if s not in out:
                out.append(s)
    # published tags first, ASSUMED last
    out.sort(key=lambda s: (s == "ASSUMED", s))
    return "+".join(out)


class Params:
    """Access: P.v(key) value, P.tag(key), P.unit(key); derived entries included."""

    def __init__(self, path=PARAMS_PATH):
        self.raw = load_raw(path)
        self.entries = dict(self.raw["params"])
        self.entries.update(self.raw.get("derived", {}) or {})
        self.meta = self.raw["meta"]
        self.conflicts = self.raw["conflicts"]
        self.hash = params_hash(path)

    def v(self, k):
        return self.entries[k]["value"]

    def tag(self, k):
        return self.entries[k]["source"]

    def unit(self, k):
        return self.entries[k]["unit"]

    def note(self, k):
        return self.entries[k].get("note", "")

    def values(self):
        return {float(e["value"]) for e in self.entries.values()}


def compute_derived(P):
    """Return dict key -> (value, unit, source, note). Pure function of the input params."""
    v, t = P.raw["params"], None
    g = lambda k: float(v[k]["value"])
    s = lambda *ks: merge_tags(*[v[k]["source"] for k in ks])
    D = {}

    def add(k, val, ks, note, unit="mm"):
        D[k] = (round(val, 6), unit, s(*ks), note)

    r_bore = g("turntable_bore") / 2
    add("bore_radius", r_bore, ["turntable_bore"], "half of turntable_bore")
    add("beam_steel_outer_x", r_bore + g("beam_steel_d2"), ["turntable_bore", "beam_steel_d2"],
        "x of counter-bore floor = bore radius + 15 mm steel")
    add("turntable_radius", r_bore + g("beam_steel_d2") + g("counterbore_depth"),
        ["turntable_bore", "beam_steel_d2", "counterbore_depth"], "x of flange front face = turntable disk radius")
    xf = D["turntable_radius"][0]
    add("x_flange_back", xf + g("flange_thk"), ["turntable_bore", "beam_steel_d2", "counterbore_depth", "flange_thk"],
        "flange back face = shared-wall equipment-room face")
    xc0 = D["x_flange_back"][0]
    ks = ["turntable_bore", "beam_steel_d2", "counterbore_depth", "flange_thk", "coll_length"]
    add("x_coll_end", xc0 + g("coll_length"), ks, "W collimator exit face")
    xce = D["x_coll_end"][0]
    add("x_pb_front", xce - g("pb_wall"), ks + ["pb_wall"], "Pb front plate front face (collimator passes through it)")
    add("x_cavity_end", xce + g("pb_cavity_len"), ks + ["pb_cavity_len"], "Pb cavity back face")
    add("x_pb_back", xce + g("pb_cavity_len") + g("pb_wall"), ks + ["pb_cavity_len", "pb_wall"], "Pb back plate back face")
    add("pb_outer_radius", g("pb_cavity_radius") + g("pb_wall"), ["pb_cavity_radius", "pb_wall"], "Pb chamber outer radius")
    add("x_cap_front", xce + g("cap_front_offset"), ks + ["cap_front_offset"], "Al cap front face")
    xcf = D["x_cap_front"][0]
    add("x_crystal_front", xcf + g("cap_wall") + g("crystal_cap_gap"), ks + ["cap_front_offset", "cap_wall", "crystal_cap_gap"],
        "Ge crystal front face")
    xq = D["x_crystal_front"][0]
    add("x_crystal_back", xq + g("crystal_len"), ks + ["cap_front_offset", "cap_wall", "crystal_cap_gap", "crystal_len"],
        "Ge crystal back face")
    add("x_cap_back", xq + g("crystal_len") + g("crystal_cap_gap") + g("cap_wall"),
        ks + ["cap_front_offset", "cap_wall", "crystal_cap_gap", "crystal_len"], "Al cap back face")
    add("source_detector", xq + g("crystal_len") / 2, ks + ["cap_front_offset", "cap_wall", "crystal_cap_gap", "crystal_len"],
        "pebble centre to crystal centre, derived from the S1/S2 stack; S2's 480 mm is geometrically impossible with a 540 mm collimator")
    D["source_detector"] = (D["source_detector"][0], "mm", "ASSUMED", D["source_detector"][3])
    add("x_throat_centre", D["source_detector"][0] - g("throat_to_detector"), ks + ["throat_to_detector", "cap_front_offset", "cap_wall", "crystal_cap_gap", "crystal_len"],
        "throat centre kept at 400 mm from detector centre (S2); lies inside the collimator")
    D["x_throat_centre"] = (D["x_throat_centre"][0], "mm", "ASSUMED", D["x_throat_centre"][3])
    add("x_can_back", D["x_cap_back"][0] + g("can_len"), ks + ["cap_front_offset", "cap_wall", "crystal_cap_gap", "crystal_len", "can_len"],
        "steel can placeholder back face")
    # building
    add("eq_x_min", D["x_flange_back"][0] - g("room_x"), ["turntable_bore", "beam_steel_d2", "counterbore_depth", "flange_thk", "room_x"],
        "equipment-room interior, far wall surface")
    add("bums_x_min", D["x_flange_back"][0] + g("wall_thk"), ["turntable_bore", "beam_steel_d2", "counterbore_depth", "flange_thk", "wall_thk"],
        "BUMS-room interior, shared-wall back surface")
    add("bums_x_max", D["bums_x_min"][0] + g("room_x"), ["turntable_bore", "beam_steel_d2", "counterbore_depth", "flange_thk", "wall_thk", "room_x"],
        "BUMS-room interior, far wall surface")
    add("floor_z", -g("axis_height"), ["axis_height"], "floor top surface z (origin on collimator axis)")
    add("ceiling_z", -g("axis_height") + g("room_z"), ["axis_height", "room_z"], "ceiling underside z")
    add("tube_top_z", g("queue_above") * g("queue_pitch") + g("pebble_dia") / 2 + g("tube_margin"),
        ["queue_above", "queue_pitch", "pebble_dia", "tube_margin"], "chute upper end")
    add("tube_bottom_z", -(g("queue_below") * g("queue_pitch") + g("pebble_dia") / 2 + g("tube_margin")),
        ["queue_below", "queue_pitch", "pebble_dia", "tube_margin"], "chute lower end")
    add("pebble_radius", g("pebble_dia") / 2, ["pebble_dia"], "half of pebble_dia")
    add("fuel_zone_radius", g("fuel_zone_dia") / 2, ["fuel_zone_dia"], "half of fuel_zone_dia")
    add("chute_outer_radius", g("chute_id") / 2 + g("chute_wall"), ["chute_id", "chute_wall"], "chute outer radius")
    add("cabinet_inner", g("cabinet_size") - 2 * g("cabinet_wall"), ["cabinet_size", "cabinet_wall"], "cabinet interior edge")
    add("eq_x_outer", D["eq_x_min"][0] - g("wall_thk"), ["turntable_bore", "beam_steel_d2", "counterbore_depth", "flange_thk", "room_x", "wall_thk"],
        "building outer face, equipment side")
    add("bums_x_outer", D["bums_x_max"][0] + g("wall_thk"), ["turntable_bore", "beam_steel_d2", "counterbore_depth", "flange_thk", "wall_thk", "room_x"],
        "building outer face, BUMS side")
    add("building_half_y", g("room_y") / 2 + g("wall_thk"), ["room_y", "wall_thk"], "building outer half-width")
    add("floor_bottom_z", -g("axis_height") - g("floor_thk"), ["axis_height", "floor_thk"], "floor underside z")
    add("roof_top_z", D["ceiling_z"][0] + g("wall_thk"), ["axis_height", "room_z", "wall_thk"], "roof top z")
    # tally positions (centres)
    add("p1_y", D["pb_outer_radius"][0] + g("p1_gap") + g("tally_radius"), ["pb_cavity_radius", "pb_wall", "p1_gap", "tally_radius"],
        "P1 y: adjacent to Pb chamber side")
    add("p1_x", (xce + g("pb_cavity_len") / 2), ks + ["pb_cavity_len"], "P1 x: mid of Pb cavity")
    add("p3_x", D["x_pb_back"][0] + g("p3_behind") , ks + ["pb_cavity_len", "pb_wall", "p3_behind"], "P3 x on axis")
    return D


def write_derived(path=PARAMS_PATH):
    P = Params(path)
    D = compute_derived(P)
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read()
    txt = re.sub(r"\nderived:.*?(?=\nconflicts:)", "", txt, flags=re.S)
    block = "\nderived:\n  # generated by station_params.py --write from the params above; do not edit by hand\n"
    for k, (val, unit, src, note) in D.items():
        block += f'  {k}: {{value: {val:g}, unit: {unit}, source: "{src}", note: "{note}"}}\n'
    txt = txt.replace("\nconflicts:", block + "conflicts:", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    return D


def check_derived_consistent(path=PARAMS_PATH):
    P = Params(path)
    D = compute_derived(P)
    stored = P.raw.get("derived", {}) or {}
    bad = []
    for k, (val, unit, src, note) in D.items():
        if k not in stored or abs(stored[k]["value"] - val) > 1e-6 or stored[k]["source"] != src:
            bad.append(k)
    return bad


if __name__ == "__main__":
    if "--write" in sys.argv:
        D = write_derived()
        for k, x in D.items():
            print(k, x[0], x[2])
    print("hash", params_hash())
