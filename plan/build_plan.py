"""Builds plan/pebble_node_plan.xlsx (sheets Phases, Tasks, Studies, Token plan).

The workbook named in the brief was not found on disk or in Drive (searched 2026-11-02), so it is
rebuilt here from brief section 2. Task text and acceptance tests are copied from the brief; no task
is added. Token caps, worker models and Vast hours are assumptions (column "Source" says so).
Run once; afterwards only tools/sheet.py writes column I (Status) of Tasks.
"""
import os
import openpyxl
from openpyxl.styles import Font, Alignment

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pebble_node_plan.xlsx")
B = "brief section 2"
A = "ASSUMPTION (sheet not found; set by conductor)"

# ID, phase, lane, name, deliverables, acceptance, blocked by, scale
TASKS = [
    ("T1.1", 1, "measurement", "Isotope inventory",
     "inventory.csv (burnup 0-200 GWd/tHM x Cs-137, Cs-134, Eu-154, Ce-144, Zr-95, Nb-95, Ru-106 activity per gHM at discharge, analytic cooling decay); sources.md",
     "every row cited; linear interpolation error on a held-out grid point < 2%", "", "toy"),
    ("T1.2", 1, "measurement", "Detector response",
     "response.npz (0-2 MeV, 256 bins; NaI(Tl) 3x3 in and coaxial HPGe: efficiency, FWHM(E), Compton kernel with backscatter bump, non-paralyzable dead time with cited tau, 1/d^2 + solid-angle geometry); response_report.md",
     "FWHM at 662 keV within 10% of cited values for both detectors", "T1.1", "toy"),
    ("T1.3", 1, "measurement", "Spectrum generator",
     "gen_spectra.py(burnup, cooling_h, sensitivity, background_cps, count_s, detector) -> 256-bin Poisson counts; spectra_toy.h5 (10,000 spectra, v2 burnup labels, cooling 6-72 h, sensitivity lognormal sigma 0.08, cited background, 20 s, both detectors)",
     "Cs-137 photopeak relative counting uncertainty at 9.2% FIMA, 10 s, 55 h cooling within 1.5x of Nabielek +-6.5%; RSD of 662 keV peak < 3% at INET stated conditions", "T1.2", "toy"),
    ("T2.1", 2, "posterior", "Scalar baseline + sensitivity input",
     "amortized MLP on [Cs-137 peak, Cs-134 peak, pass, sensitivity_measured = true x (1+N(0,0.02))]; per-pebble nuisance; test at sensitivity 0.70, 0.85, 1.00, 1.15, 1.30 (train 0.85-1.15)",
     "90% coverage in [0.87, 0.93] at all five sensitivities", "T1.3", "toy"),
    ("T2.2", 2, "posterior", "1D CNN on spectra",
     "Conv1d(1-16,k7)-Conv1d(16-32,k7)-pool-FC(64)-(mu, log var), sensitivity at FC; Gaussian NLL; pebble-clustered split conformal; <= 50k params; <= 40 min laptop CPU",
     "NLL better than T2.1 on the same test split; coverage in band at all five sensitivities", "T1.3", "toy"),
    ("T2.3", 2, "posterior", "Full-scale posterior job (Vast)",
     "named in brief section 1 as a Vast job; no spec given in the brief; spec to be written in VAST_GO.md", "not given in brief",
     "T1.3,T2.1,T2.2,T4.1,T4.2,T5.1,T6.1,T7.1", "full"),
    ("T3.1", 3, "posterior", "Multi-pass update",
     "sequential Gaussian update across passes with DEM per-pass burnup-increment prior (features_v2.h5) and T2.1 per-pass likelihood; width and coverage by pass, independent vs sequential; decision error vs 160",
     "width reduction reported with CI; coverage held in band", "T2.1", "toy"),
    ("T4.1", 4, "calibration", "Calibration report",
     "on pred_observed_v2 and seismic outputs: pebble-clustered split conformal, CRPS, interval score, reliability 50-98; decompose building 96.4% into training-range vs variance-head effects (predicted sigma vs residual sigma by d bin)",
     "coverage within 1 pp per level after clustered conformal in-distribution; one-paragraph explanation of the over-coverage with the numbers", "", "toy"),
    ("T4.2", 4, "calibration", "Shift tests",
     "coverage, width, NLL at sensitivity offsets -30, -15, 0, +15, +30% with and without the sensitivity input; flow-regime shift with mu 0.6 runs",
     "curves with CIs for all levels", "T2.1", "toy"),
    ("T5.1", 5, "hardware", "Quantization rule",
     "v2 MLP + 3 retrained variants at target widths 2.4, 5, 8.6 GWd/tHM (vary measurement noise); dynamic PTQ, static PTQ (1,000 calib), QAT (10 epochs); RMS perturbation of mu and sigma separately; coverage",
     "table coverage vs (width / sigma-perturbation) for 9 model x method cells; ratio below which coverage drops > 3 pp identified", "", "toy"),
    ("T5.2", 5, "hardware", "hls4ml sweep (no board)",
     "convert v2 MLP; ap_fixed<16,6>, <12,4>, <10,4>, <8,3>, <6,2>; C-simulation coverage on held-out set; resource estimates",
     "coverage vs bit width curve; the width at which calibration fails", "", "toy"),
    ("T6.1", 6, "monitoring", "Monitoring",
     "CUSUM on Cs-137 peak counts conditioned on pass and measured sensitivity; check-source cadence 1/h, 1/shift, 1/day; offsets 3, 5, 10%; TPR, delay (pebbles), FPR/day at 1,020 and 3,800 pebbles/day",
     "table with CIs; cadence achieving TPR >= 95% at 5% with FPR <= 0.1/day named, or reported as not achievable", "T2.1", "toy"),
    ("T7.1", 7, "dem", "DEM timing",
     "YADE 10k pebbles, 6 passes, chute 4 diameters with cited reinsertion geometry; one run; wall time; residence-time distribution vs the 3,500 runs",
     "timing.md with projection for 20k and 50k and a recommended Vast CPU instance", "", "toy"),
    ("T7.2", 7, "dem", "Full-scale DEM job (Vast)", "named in brief section 1 as a Vast job; no spec given in the brief", "not given in brief",
     "T1.3,T2.1,T2.2,T4.1,T4.2,T5.1,T6.1,T7.1", "full"),
    ("T7.3", 7, "dem", "Full-scale DEM job (Vast)", "named in brief section 1 as a Vast job; no spec given in the brief", "not given in brief",
     "T1.3,T2.1,T2.2,T4.1,T4.2,T5.1,T6.1,T7.1", "full"),
]
PHASES = [(1, "Measurement model"), (2, "Posterior"), (3, "Multi-pass update"), (4, "Calibration"), (5, "Hardware"),
          (6, "Monitoring"), (7, "DEM scale-up")]
# per-task token cap, worker model (assumptions)
CAP = {"T1.1": 250_000, "T1.2": 200_000, "T1.3": 150_000, "T2.1": 150_000, "T2.2": 150_000, "T2.3": 100_000,
       "T3.1": 120_000, "T4.1": 150_000, "T4.2": 120_000, "T5.1": 200_000, "T5.2": 200_000, "T6.1": 150_000,
       "T7.1": 150_000, "T7.2": 100_000, "T7.3": 100_000}
LANE_DAILY = {"measurement": 600_000, "calibration": 300_000, "hardware": 500_000, "dem": 300_000,
              "posterior": 500_000, "monitoring": 300_000}
STUDIES = [
    ("T2.1/T2.2", "test sensitivity", "0.70, 0.85, 1.00, 1.15, 1.30 (train 0.85-1.15)"),
    ("T4.1", "reliability levels", "50-98%"),
    ("T4.2", "sensitivity offset", "-30, -15, 0, +15, +30% x {with, without} sensitivity input; mu 0.6 flow regime"),
    ("T5.1", "target width x method", "{2.4, 5, 8.6} GWd/tHM retrained + v2 x {dynamic PTQ, static PTQ, QAT}"),
    ("T5.2", "fixed-point type", "ap_fixed<16,6>, <12,4>, <10,4>, <8,3>, <6,2>"),
    ("T6.1", "cadence x offset x throughput", "{1/h, 1/shift, 1/day} x {3, 5, 10%} x {1,020, 3,800 pebbles/day}"),
    ("T7.1", "DEM size projection", "10k measured; 20k, 50k projected"),
]


def main():
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "Phases"
    ws.append(["Phase", "Name", "Tasks", "Toy tasks passed", "Vast jobs", "Expected Vast hours", "Source"])
    for i, (p, name) in enumerate(PHASES, 2):
        ids = [t[0] for t in TASKS if t[1] == p]
        ws.append([p, name, ", ".join(ids), f'=COUNTIFS(Tasks!B:B,{p},Tasks!I:I,"passed")',
                   ", ".join(t[0] for t in TASKS if t[1] == p and t[7] == "full"),
                   "TBD from T7.1 timing / T2.2 train time" if p in (2, 7) else "", A if p in (2, 7) else B])
    t = wb.create_sheet("Tasks")
    t.append(["Task ID", "Phase", "Lane", "Name", "Deliverables", "Acceptance test", "Blocked by", "Scale", "Status", "Source"])
    for r in TASKS:
        t.append(list(r) + ["not started", B if r[7] == "toy" else "brief section 1 (name only)"])
    s = wb.create_sheet("Studies")
    s.append(["Task", "Factor", "Levels", "Source"])
    for r in STUDIES:
        s.append(list(r) + [B])
    k = wb.create_sheet("Token plan")
    k.append(["Task ID", "Lane", "Worker model", "Cap per task (tokens)", "Source", "", "Lane", "Daily cap per lane",
              "Task caps in lane", "Source"])
    for i, r in enumerate(TASKS, 2):
        k.append([r[0], r[2], "sonnet", CAP[r[0]], A])
    for j, (lane, cap) in enumerate(LANE_DAILY.items(), 2):
        k.cell(j, 7, lane); k.cell(j, 8, cap); k.cell(j, 9, f'=SUMIF(B:B,G{j},D:D)'); k.cell(j, 10, A)
    k.cell(len(LANE_DAILY) + 3, 7, "conductor"); k.cell(len(LANE_DAILY) + 3, 8, "fable (brief section 0)")
    k.cell(len(LANE_DAILY) + 4, 7, "verifier"); k.cell(len(LANE_DAILY) + 4, 8, "fable (brief section 0)")
    for sh in wb.worksheets:
        for c in sh[1]:
            c.font = Font(bold=True)
        for row in sh.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        for col, w in zip("ABCDEFGHIJ", (9, 8, 13, 26, 60, 50, 22, 9, 12, 26)):
            sh.column_dimensions[col].width = w
    wb.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
