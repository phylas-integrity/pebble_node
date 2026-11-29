# alias of tools/orphans.py: the briefs call it orphan_numbers.py
"""Orphan-number harness, copied from pebble_twin/yade_demo/tests/test_acceptance.py (TOK, all_numbers, traceable).

A number in a report is traceable when it equals a number in a results JSON (also as a percent of a
fraction, or negated), or appears verbatim in an allowed source text (e.g. sources.md for a cited value).
    from tools.orphans import orphans
    assert not orphans(report_text, [json1, json2], allowed_texts=[sources_md])
"""
import json
import re

TOK = re.compile(r"(?<![A-Za-z\d.,\-])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![A-Za-z\d])|(?<![A-Za-z\d.,\-])\d+(?:\.\d+)?(?![A-Za-z\d])")


def all_numbers(o, out=None):
    out = set() if out is None else out
    if isinstance(o, dict):
        for v in o.values():
            all_numbers(v, out)
    elif isinstance(o, list):
        for v in o:
            all_numbers(v, out)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        out.add(round(float(o), 6))
    return out


def traceable(tok, nums, txt):
    v = float(tok.replace(",", ""))
    return (round(v, 6) in nums or round(-v, 6) in nums or round(v / 100, 6) in nums or round(v / 100, 3) in nums
            or re.search(r"(?<![\d.])" + re.escape(tok) + r"(?!\d)", txt) is not None)


def rounded_in(tok, nums):
    """tok matches some JSON number rounded to tok's decimals (e.g. 88.9 from 0.88893)."""
    v = float(tok.replace(",", ""))
    d = len(tok.split(".")[1]) if "." in tok else 0
    return any(round(n, d) == v or round(100 * n, d) == v for n in nums)


def orphans(text, json_paths, allowed_texts=(), allow_rounding=True):
    nums = set()
    for p in json_paths:
        all_numbers(json.load(open(p, encoding="utf-8")), nums)
    txt = "\n".join(allowed_texts)
    return sorted({t for t in TOK.findall(text)
                   if not traceable(t, nums, txt) and not (allow_rounding and rounded_in(t, nums))})
