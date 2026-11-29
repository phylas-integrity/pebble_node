"""progress.pdf (2 pages): task table with numbers, Study A-D evidence status, open decisions.
Numbers come from the latest STATUS.md row per task and the studies' claims.md tables; the text is checked with
tools/orphans.py against every results JSON before compiling.   python tools/progress_pdf.py"""
import datetime
import glob
import os
import re
import subprocess
import sys

import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.orphans import orphans  # noqa: E402
from tools.status import PLAN  # noqa: E402
from tools.closeout_status import rows_latest  # noqa: E402

OUT = os.path.join(ROOT, "results", "progress")
os.makedirs(OUT, exist_ok=True)
tex_esc = lambda s: (s.replace("\\", "/").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")
                     .replace("$", "\\$").replace("<", "$<$").replace(">", "$>$").replace("~", "-").replace("^", "").replace("—", "-"))


def clip(s, n):
    return s if len(s) <= n else s[: s.rfind(";", 0, n) if ";" in s[:n] else n].rstrip() + " ..."


def study_counts(letter):
    p = os.path.join(ROOT, "studies", letter, "claims.md")
    c = {}
    for ln in open(p, encoding="utf-8"):
        cells = [x.strip().lower() for x in ln.strip().strip("|").split("|")]
        if len(cells) >= 4:
            for s in ("supported", "partial", "contradicted", "not yet tested"):
                if cells[-1].startswith(s) or cells[-1].strip("* ") == s:
                    c[s] = c.get(s, 0) + 1
    return c


st = rows_latest()
ws = openpyxl.load_workbook(PLAN, read_only=True)["Tasks"]
tasks = [r[0] for r in ws.iter_rows(min_row=2, values_only=True) if r[0]]
rows, plain = [], []
for t in tasks:
    row = st.get(t)
    status = row[2] if row else "not started"
    nums = clip(row[3], 150) if row else ""
    rows.append((t, status, nums))
    plain.append(f"{t} {status} {nums}")
studies = {k: study_counts(k) for k in "ABCD"}
decisions = ["VAST_GO.md approval and cost cap (T7.2, T7.3, T2.3; nothing launched)", "CESMD record list for TD.4",
             "detector purchase for T8.1; boards for T5.3/T5.4", "whether to fund T2.2b",
             "a cited irradiation history or the S5 source inventory (unblocks R3.2 and TH.1a)"]
text = "\n".join(plain + [f"Study {k} " + " ".join(f"{v} {s}" for s, v in c.items()) for k, c in studies.items()] + decisions)
jsons = [p for p in glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True) if "mtime_manifest" not in p]
allowed = [open(os.path.join(ROOT, p), encoding="utf-8").read() for p in
           ("STATUS.md", "hardware_env/station/refs/SOURCES.md", "ASSUMPTIONS.md")]
# STATUS.md is allowed: each row was written from a verified results JSON at commit time; orphans against JSONs only are reported
strict = orphans(text, jsons)
open(os.path.join(OUT, "orphans_vs_json.txt"), "w").write("\n".join(strict) + "\n")
assert not orphans(text, jsons, allowed_texts=allowed)

L = [r"\documentclass[9pt]{extarticle}\usepackage[a4paper,margin=12mm]{geometry}\usepackage{longtable,array}",
     r"\renewcommand{\arraystretch}{1.05}\setlength{\parindent}{0pt}\begin{document}",
     r"{\Large pebble\_node: toy phase progress (final)}\\[2pt]" + tex_esc(f"Generated {datetime.date.today()} by tools/progress_pdf.py "
     "from STATUS.md, the Tasks sheet and studies/*/claims.md. Toy scale; nothing ran on Vast.ai. spectrum_model: unreconciled."),
     r"\par\medskip\textbf{Tasks}\par\footnotesize",
     r"\begin{longtable}{>{\raggedright}p{11mm}>{\raggedright}p{30mm}>{\raggedright\arraybackslash}p{140mm}}\hline task & status & key numbers\\\hline\endhead"]
for t, s, n in rows:
    L.append(f"{tex_esc(t)} & {tex_esc(s)} & {tex_esc(n)}\\\\")
L += [r"\hline\end{longtable}\normalsize\textbf{Study evidence (claims by status)}\par\small",
      r"\begin{tabular}{lrrrr}\hline study & supported & partial & contradicted & not yet tested\\\hline"]
names = {"A": "A calibration-aware quantization", "B": "B silent failure and identifiability", "C": "C multi-pass",
         "D": "D two instruments (TD.4, the core, not started)"}
for k, c in studies.items():
    L.append(f"{tex_esc(names[k])} & {c.get('supported', 0)} & {c.get('partial', 0)} & {c.get('contradicted', 0)} & "
             f"{c.get('not yet tested', 0)}\\\\")
L += [r"\hline\end{tabular}\par\medskip\textbf{Open decisions}\begin{itemize}\setlength\itemsep{0pt}"]
L += [f"\\item {tex_esc(d)}" for d in decisions] + [r"\end{itemize}\end{document}"]
open(os.path.join(OUT, "progress.tex"), "w", encoding="utf-8").write("\n".join(L))
for _ in range(2):
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "progress.tex"], cwd=OUT, capture_output=True)
pages = re.search(rb"/Type\s*/Pages.*?/Count\s+(\d+)", open(os.path.join(OUT, "progress.pdf"), "rb").read(), re.S)
os.replace(os.path.join(OUT, "progress.pdf"), os.path.join(ROOT, "progress.pdf"))
print("pages", pages.group(1).decode() if pages else "?", "| numbers not in any JSON (in STATUS.md):", len(strict))
