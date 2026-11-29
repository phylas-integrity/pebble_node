"""Generate hardware/t5_2/report.md from results/T5.2.json (every number is read from the JSON)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
d = json.load(open(os.path.join(ROOT, "results", "T5.2.json")))
prereg = open(os.path.join(HERE, "prereg.md")).read().strip()
W = [(16, 6), (12, 4), (10, 4), (8, 3), (6, 2)]
f32 = d["float32"]
pc = lambda x, n=2: f"{100 * x:.{n}f}"
ci = lambda c: f"[{pc(c[0])}, {pc(c[1])}]"


def row(r):
    return (f"| {r['type'].replace('ap_fixed','')} | {r['total_bits']} | {pc(r['coverage90'])} | {ci(r['coverage90_cluster_ci'])} | "
            f"{r['drop_pp']:.2f} | {r['rms_mu_pert_std']:.4f} | {r['rms_sigma_rel_pert']:.4f} | {r['mean_width90_real']:.2f} | "
            f"{'FAIL' if r['fails_band'] else 'ok'} | {'FAIL' if r['fails_drop'] else 'ok'} |")


hdr = ("| type | total bits | coverage90 (%) | pebble-cluster bootstrap 95% CI (%) | drop vs float32 (pp) | RMS mu perturbation (std units) | "
       "RMS sigma relative perturbation | mean 90% width (real units) | C1 band | C2 drop |\n|---|---|---|---|---|---|---|---|---|---|")
prim = "\n".join(row(d["widths"][f"trn_wrap_{t}_{i}"]) for t, i in W)
sec = "\n".join(row(d["widths"][f"rnd_sat_{t}_{i}"]) for t, i in W)
sup = "\n".join(row(r) for r in d["supplementary_trn_wrap_widths"].values())
ff = d["first_fail"]
h = d["hls4ml"]
ref = d["ref_hls_ap_fixed_32_12"]
res = d["resources_analytic"]
r4 = d["resources_rule4ml_pynq_z2_hls4ml1_1_0"]
rt = "\n".join(
    f"| ap_fixed<{t},{i}> | {res[f'w{t}_{i}']['totals']['mults_total']} | {res[f'w{t}_{i}']['totals']['mults_nonzero']} | "
    f"{res[f'w{t}_{i}']['totals']['dsp']} | {res[f'w{t}_{i}']['totals']['lut_mult']} | {res[f'w{t}_{i}']['totals']['lut_add']} | "
    f"{res[f'w{t}_{i}']['totals']['lut_total_est']} | {res[f'w{t}_{i}']['totals']['weight_bits']} | {res[f'w{t}_{i}']['totals']['bram18k_if_reuse_gt1']} |"
    for t, i in W)
r4t = "\n".join(
    f"| ap_fixed<{t},{i}> | {r4[f'w{t}_{i}']['lut']:.0f} | {r4[f'w{t}_{i}']['dsp']:.1f} | {r4[f'w{t}_{i}']['ff']:.0f} | {r4[f'w{t}_{i}']['bram']:.2f} | {r4[f'w{t}_{i}']['cycles']:.1f} |"
    for t, i in W)

txt = f"""# T5.2 hls4ml bit-width sweep (no board)

Scale: toy. Model: the v2 amortised-posterior MLP (3-64-64-2, ReLU, {d['model'].split(',')[-1].strip()}), outputs mu and log-variance of burnup in standardised units. Held-out set: {d['heldout']}, {d['n_heldout']} passes from {d['n_pebbles']} pebbles.

## Result in one paragraph

Float32 90% coverage is reproduced exactly ({pc(f32['coverage90'])} percent, pebble-cluster 95% CI {ci(f32['coverage90_cluster_ci'])}). With hls4ml defaults for fixed-point (AP_TRN, AP_WRAP), calibration already fails at the widest width in the requested list, ap_fixed<16,6>: coverage {pc(d['widths']['trn_wrap_16_6']['coverage90'])} percent, {d['widths']['trn_wrap_16_6']['drop_pp']:.2f} pp below float32, outside the pre-registered band, and both criteria trip there. The supplementary wider sweep shows plain truncation recovers only at {d['supplementary_trn_wrap_widths']['trn_wrap_18_6']['total_bits']} total bits (ap_fixed<18,6>, coverage {pc(d['supplementary_trn_wrap_widths']['trn_wrap_18_6']['coverage90'])} percent); ap_fixed<14,6> fails like ap_fixed<12,4>. With rounding and saturation (AP_RND, AP_SAT) the model is calibrated down to ap_fixed<12,4> (coverage {pc(d['widths']['rnd_sat_12_4']['coverage90'])} percent) and first fails at ap_fixed<10,4,AP_RND,AP_SAT> ({pc(d['widths']['rnd_sat_10_4']['coverage90'])} percent). Below that, <8,3> and <6,2> are not merely miscalibrated but broken: input range (standardised inputs reach {d['input_z_max']:.1f}, <8,3> spans about plus or minus 4, <6,2> plus or minus 2) and output log-variance saturate, and nominal-interval coverage exceeds the band from the other side because intervals become very wide.

## Pre-registration (verbatim, written {open(os.path.join(HERE, 'prereg_timestamp.txt')).read().strip()} before the sweep)

{prereg}

## Method

- Conversion: real hls4ml {h['hls4ml']} PyTorch frontend, backend {h['backend']}, IOType {h['io_type']}, Strategy {h['strategy']}, ReuseFactor {h['reuse_factor']}, one precision applied to the whole model (weights, biases, accumulators, layer results, input and output; verified in the generated defines.h and the per-layer types saved in hls_run_info.json).
- Simulation: hls_model.compile() then predict(): the generated C++ with Xilinx ap_fixed headers, compiled and run (bit-accurate C emulation). The C++ compiler is zig c++ ({h['compiler']}). Deviation: the Docker engine on this host was unresponsive, and the host has no g++, so the build used the pip ziglang clang through a g++ shim. The std::complex<ap_fixed> specialisation headers were stubbed in the generated copies (ambiguous with libc++; unused by an MLP). Arithmetic headers are untouched. This is not a numpy emulator.
- Standardisation: input z-scoring and output de-standardisation (mu times y_std plus y_mean, sigma = exp(0.5 log-var) times y_std) stay in float outside the HLS model, as does the interval construction. Inputs enter the HLS model as float32 and are cast to the model type by the generated code.
- Reference check: ap_fixed<32,12> through the same toolchain gives coverage {pc(ref['coverage90'])} percent against float32 {pc(f32['coverage90'])} percent, so the toolchain itself does not move the result.
- Uncertainty: pebble-clustered bootstrap, {d['bootstrap']['n_resamples']} resamples, seed {d['bootstrap']['seed']}. Perturbations are RMS differences versus the float32 network on the same {d['n_heldout']} inputs (mu in standardised units; sigma as a relative error).

## Primary sweep: plain ap_fixed (AP_TRN, AP_WRAP)

{hdr}
{prim}

First width failing C1 (band, outside {100 * d['criteria']['band_low']:.0f}-{100 * d['criteria']['band_high']:.0f} percent): {ff['trn_wrap']['band']} ({ff['trn_wrap']['band_bits']} bits). First width failing C2 (more than {d['criteria']['drop_pp_max']:.0f} pp below float32, i.e. below {pc(d['criteria']['drop_threshold_coverage'], 1)} percent): {ff['trn_wrap']['drop']} ({ff['trn_wrap']['drop_bits']} bits). Coverage is not monotone in width below 10 bits: ap_fixed<10,4> is the worst, and <8,3> and <6,2> partly recover because wrap-around and saturation of the log-variance produce huge, essentially random, intervals. A higher coverage there is not calibration.

## Secondary sweep: AP_RND and AP_SAT (not part of the pre-registered verdict)

{hdr}
{sec}

First width failing C1: {ff['rnd_sat']['band']} ({ff['rnd_sat']['band_bits']} bits). First width failing C2: {ff['rnd_sat']['drop']} ({ff['rnd_sat']['drop_bits']} bits). The 8 and 6 bit rows exceed the band from above (over-wide intervals), with a mean 90% width much larger than the float32 width.

## Supplementary wider widths, AP_TRN and AP_WRAP (outside the five-width brief)

{hdr}
{sup}

Mean error over the held-out set at ap_fixed<16,6> is a mu bias of {d['widths']['trn_wrap_16_6']['mean_mu_pert_std']:.4f} std units and a log-variance bias of {d['widths']['trn_wrap_16_6']['mean_logvar_pert']:.4f}, consistent with the one-sided bias of truncation (rounding toward minus infinity) accumulating through 64-input sums; with AP_RND the same width has biases of {d['widths']['rnd_sat_16_6']['mean_mu_pert_std']:.4f} and {d['widths']['rnd_sat_16_6']['mean_logvar_pert']:.4f}. This mechanism is an interpretation of the numbers, not a separate experiment.

## Figure

figs/coverage_vs_bits.png: coverage versus total bits with bootstrap error bars, float32 reference, the pre-registered band and the 3 pp line (all from results/T5.2.json).

## Resource estimates (no synthesis was run: Vivado and Vitis are not installed)

Analytic, not synthesis. Assumptions: fully unrolled (reuse factor 1, io_parallel); one multiplier per weight that is non-zero after quantisation (AP_TRN); a multiplier maps to a DSP when the type is at least {d['dsp_min_operand_bits_assumed']} bits wide, otherwise to LUTs at about bits squared each; adder tree of (inputs minus one) adders per output at accumulator width; weights are constants in logic so BRAM is zero at reuse factor 1 (the last column gives the 18 Kb block count if the weights were stored in memory, i.e. reuse factor above 1). The LUT-multiplier rule is crude (constant-coefficient multipliers are usually cheaper) so the 8-bit LUT total is an upper-bound style figure, not a prediction.

| type | multipliers | non-zero after quantisation | DSP | LUT multipliers | LUT adders | LUT total | weight bits | BRAM18K if stored |
|---|---|---|---|---|---|---|---|---|
{rt}

rule4ml {d['rule4ml_note'].split('(')[0].strip()} (learned regressor, not synthesis; pynq-z2, hls4ml 1.1.0 rows, median over Vivado versions, Latency, reuse factor 1):

| type | LUT | DSP | FF | BRAM | cycles |
|---|---|---|---|---|---|
{r4t}

rule4ml disagrees with the analytic count by more than an order of magnitude in DSP (a few tens of DSPs versus several thousand multipliers), because it was trained on much smaller or more heavily pipelined networks; a 64x64 layer at reuse factor 1 needs thousands of multiplies by construction. Treat the analytic multiplier counts as the structural fact and both LUT/DSP totals as unvalidated until a synthesis run. A board-sized design would need reuse factor above 1.

## Caveats

- One trained network, one held-out set (toy scale); widths are chosen from the brief, not tuned.
- ap_fixed integer bits were taken from the brief and not re-tuned per layer; the failure at 16 bits with truncation is partly an integer/fraction split choice (ten fractional bits) and partly the rounding mode. Per-layer precision and rounding would move the threshold; they were out of scope.
- C-simulation here is the hls4ml x86 emulation with the zig/clang toolchain. Results for ap_fixed arithmetic should be identical with g++ (the ap_types are the same headers) but this was not cross-checked, since Docker was unavailable.
"""
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write(txt)
print(len(txt))
