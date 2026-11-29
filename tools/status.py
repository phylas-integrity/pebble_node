"""STATUS.md (append-only) and Tasks!I (Status) writers.  Conductor/verifier only; workers never call these.
    python tools/status.py T4.1 passed "cov90 0.901 ..." <commit>
"""
import datetime
import re
import os
import sys

import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUS = os.path.join(ROOT, "STATUS.md")
PLAN = os.path.join(ROOT, "plan", "pebble_node_plan.xlsx")
HEAD = "| time | task | status | numbers | commit |\n|---|---|---|---|---|\n"


def append(task, status, numbers="", commit=""):
    new = not os.path.exists(STATUS)
    with open(STATUS, "a", encoding="utf-8") as f:
        if new:
            f.write("# STATUS (append-only)\n\n" + HEAD)
        t = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        f.write(f"| {t} | {task} | {status} | {numbers.replace('|', '/')} | {commit} |\n")


def latest():
    """task -> last status in STATUS.md"""
    out = {}
    if os.path.exists(STATUS):
        for ln in open(STATUS, encoding="utf-8"):
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            if len(c) == 5 and re.match(r"^[A-Z]+[0-9]*.[0-9]", c[1]):
                out[c[1]] = c[2]
    return out


def set_sheet_status(task, status):
    """write only column I of Tasks; formulas elsewhere are left as stored (openpyxl keeps them as strings)."""
    wb = openpyxl.load_workbook(PLAN)
    ws = wb["Tasks"]
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, 1).value == task:
            ws.cell(r, 9).value = status
            break
    else:
        raise KeyError(task)
    wb.save(PLAN)


def ready(task):
    """blockers all passed"""
    wb = openpyxl.load_workbook(PLAN, read_only=True)
    st = latest()
    for row in wb["Tasks"].iter_rows(min_row=2, values_only=True):
        if row[0] == task:
            return all(st.get(b.strip()) == "passed" for b in (row[6] or "").split(",") if b.strip())
    raise KeyError(task)


if __name__ == "__main__":
    task, status = sys.argv[1], sys.argv[2]
    append(task, status, *(sys.argv[3:5]))
    set_sheet_status(task, status)
