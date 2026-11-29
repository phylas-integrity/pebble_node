# T5.2 hls4ml bit-width sweep (no board)

Scale: toy. Model: the v2 amortised-posterior MLP (3-64-64-2, ReLU, 4546 parameters), outputs mu and log-variance of burnup in standardised units. Held-out set: test (a): mu 0.4 seed 3, odd pebble ids, 8896 passes from 1750 pebbles.

## Result in one paragraph

Float32 90% coverage is reproduced exactly (88.87 percent, pebble-cluster 95% CI [88.19, 89.53]). With hls4ml defaults for fixed-point (AP_TRN, AP_WRAP), calibration already fails at the widest width in the requested list, ap_fixed<16,6>: coverage 83.13 percent, 5.74 pp below float32, outside the pre-registered band, and both criteria trip there. The supplementary wider sweep shows plain truncation recovers only at 18 total bits (ap_fixed<18,6>, coverage 88.59 percent); ap_fixed<14,6> fails like ap_fixed<12,4>. With rounding and saturation (AP_RND, AP_SAT) the model is calibrated down to ap_fixed<12,4> (coverage 87.97 percent) and first fails at ap_fixed<10,4,AP_RND,AP_SAT> (83.97 percent). Below that, <8,3> and <6,2> are not merely miscalibrated but broken: input range (standardised inputs reach 6.6, <8,3> spans about plus or minus 4, <6,2> plus or minus 2) and output log-variance saturate, and nominal-interval coverage exceeds the band from the other side because intervals become very wide.

## Pre-registration (verbatim, written 2026-11-02T09:01:11-08:00 before the sweep)

Pre-registration (written before any ap_fixed width other than the 32-bit reference was simulated).

Calibration is declared to FAIL at a given bit width if either criterion holds on the held-out set (test (a), mu 0.4 seed 3, odd pebble ids, 8,896 passes), using the nominal central 90% Gaussian interval (z = 1.645, no conformal rescaling):
  C1 (band): 90% coverage lies outside [87, 93] percent.
  C2 (drop): 90% coverage is more than 3 percentage points below the float32 coverage (88.9 percent), i.e. below 85.9 percent.
Both criteria are reported with the first width (walking from wide to narrow) that fails each. Coverage uncertainty is a pebble-clustered bootstrap (2,000 resamples). The primary sweep uses plain ap_fixed<W,I> (AP_TRN, AP_WRAP) for weights, biases, accumulators and results; a secondary sweep with AP_RND and AP_SAT is reported separately and does not change the pre-registered verdict.

## Method

- Conversion: real hls4ml 1.3.0 PyTorch frontend, backend Vivado, IOType io_parallel, Strategy Latency, ReuseFactor 1, one precision applied to the whole model (weights, biases, accumulators, layer results, input and output; verified in the generated defines.h and the per-layer types saved in hls_run_info.json).
- Simulation: hls_model.compile() then predict(): the generated C++ with Xilinx ap_fixed headers, compiled and run (bit-accurate C emulation). The C++ compiler is zig c++ (zig c++ (clang 21.1.0 from pip ziglang), target x86_64-windows-gnu, libc++, -O3 -std=c++11, via g++ shim; Docker engine unavailable on host (API returned HTTP 500 / hung)). Deviation: the Docker engine on this host was unresponsive, and the host has no g++, so the build used the pip ziglang clang through a g++ shim. The std::complex<ap_fixed> specialisation headers were stubbed in the generated copies (ambiguous with libc++; unused by an MLP). Arithmetic headers are untouched. This is not a numpy emulator.
- Standardisation: input z-scoring and output de-standardisation (mu times y_std plus y_mean, sigma = exp(0.5 log-var) times y_std) stay in float outside the HLS model, as does the interval construction. Inputs enter the HLS model as float32 and are cast to the model type by the generated code.
- Reference check: ap_fixed<32,12> through the same toolchain gives coverage 88.88 percent against float32 88.87 percent, so the toolchain itself does not move the result.
- Uncertainty: pebble-clustered bootstrap, 2000 resamples, seed 1234. Perturbations are RMS differences versus the float32 network on the same 8896 inputs (mu in standardised units; sigma as a relative error).

## Primary sweep: plain ap_fixed (AP_TRN, AP_WRAP)

| type | total bits | coverage90 (%) | pebble-cluster bootstrap 95% CI (%) | drop vs float32 (pp) | RMS mu perturbation (std units) | RMS sigma relative perturbation | mean 90% width (real units) | C1 band | C2 drop |
|---|---|---|---|---|---|---|---|---|---|
| <16,6> | 16 | 83.13 | [82.28, 83.93] | 5.74 | 0.0381 | 0.0634 | 9.17 | FAIL | FAIL |
| <12,4> | 12 | 57.68 | [56.53, 58.77] | 31.19 | 0.1281 | 0.2698 | 10.92 | FAIL | FAIL |
| <10,4> | 10 | 38.85 | [37.99, 39.72] | 50.02 | 0.4233 | 1.4329 | 20.88 | FAIL | FAIL |
| <8,3> | 8 | 59.18 | [58.44, 59.97] | 29.69 | 0.8244 | 40.3055 | 65.74 | FAIL | FAIL |
| <6,2> | 6 | 79.95 | [79.16, 80.71] | 8.93 | 1.5133 | 15.3209 | 130.08 | FAIL | FAIL |

First width failing C1 (band, outside 87-93 percent): ap_fixed<16,6> (16 bits). First width failing C2 (more than 3 pp below float32, i.e. below 85.9 percent): ap_fixed<16,6> (16 bits). Coverage is not monotone in width below 10 bits: ap_fixed<10,4> is the worst, and <8,3> and <6,2> partly recover because wrap-around and saturation of the log-variance produce huge, essentially random, intervals. A higher coverage there is not calibration.

## Secondary sweep: AP_RND and AP_SAT (not part of the pre-registered verdict)

| type | total bits | coverage90 (%) | pebble-cluster bootstrap 95% CI (%) | drop vs float32 (pp) | RMS mu perturbation (std units) | RMS sigma relative perturbation | mean 90% width (real units) | C1 band | C2 drop |
|---|---|---|---|---|---|---|---|---|---|
| <16,6,AP_RND,AP_SAT> | 16 | 89.16 | [88.51, 89.80] | -0.29 | 0.0031 | 0.0016 | 8.63 | ok | ok |
| <12,4,AP_RND,AP_SAT> | 12 | 87.97 | [87.25, 88.65] | 0.90 | 0.0117 | 0.0081 | 8.63 | ok | ok |
| <10,4,AP_RND,AP_SAT> | 10 | 83.97 | [83.20, 84.72] | 4.90 | 0.0337 | 0.0345 | 8.42 | FAIL | FAIL |
| <8,3,AP_RND,AP_SAT> | 8 | 95.28 | [94.85, 95.72] | -6.41 | 0.0991 | 1.7397 | 19.50 | FAIL | ok |
| <6,2,AP_RND,AP_SAT> | 6 | 95.89 | [95.46, 96.31] | -7.01 | 0.2878 | 6.2551 | 52.98 | FAIL | ok |

First width failing C1: ap_fixed<10,4,AP_RND,AP_SAT> (10 bits). First width failing C2: ap_fixed<10,4,AP_RND,AP_SAT> (10 bits). The 8 and 6 bit rows exceed the band from above (over-wide intervals), with a mean 90% width much larger than the float32 width.

## Supplementary wider widths, AP_TRN and AP_WRAP (outside the five-width brief)

| type | total bits | coverage90 (%) | pebble-cluster bootstrap 95% CI (%) | drop vs float32 (pp) | RMS mu perturbation (std units) | RMS sigma relative perturbation | mean 90% width (real units) | C1 band | C2 drop |
|---|---|---|---|---|---|---|---|---|---|
| <14,6> | 14 | 57.68 | [56.53, 58.77] | 31.19 | 0.1281 | 0.2698 | 10.92 | FAIL | FAIL |
| <18,6> | 18 | 88.59 | [87.88, 89.26] | 0.28 | 0.0089 | 0.0160 | 8.76 | ok | ok |
| <20,6> | 20 | 88.96 | [88.28, 89.63] | -0.09 | 0.0022 | 0.0040 | 8.66 | ok | ok |
| <24,6> | 24 | 88.91 | [88.22, 89.56] | -0.03 | 0.0001 | 0.0003 | 8.63 | ok | ok |

Mean error over the held-out set at ap_fixed<16,6> is a mu bias of -0.0346 std units and a log-variance bias of 0.1225, consistent with the one-sided bias of truncation (rounding toward minus infinity) accumulating through 64-input sums; with AP_RND the same width has biases of 0.0022 and 0.0011. This mechanism is an interpretation of the numbers, not a separate experiment.

## Figure

figs/coverage_vs_bits.png: coverage versus total bits with bootstrap error bars, float32 reference, the pre-registered band and the 3 pp line (all from results/T5.2.json).

## Resource estimates (no synthesis was run: Vivado and Vitis are not installed)

Analytic, not synthesis. Assumptions: fully unrolled (reuse factor 1, io_parallel); one multiplier per weight that is non-zero after quantisation (AP_TRN); a multiplier maps to a DSP when the type is at least 9 bits wide, otherwise to LUTs at about bits squared each; adder tree of (inputs minus one) adders per output at accumulator width; weights are constants in logic so BRAM is zero at reuse factor 1 (the last column gives the 18 Kb block count if the weights were stored in memory, i.e. reuse factor above 1). The LUT-multiplier rule is crude (constant-coefficient multipliers are usually cheaper) so the 8-bit LUT total is an upper-bound style figure, not a prediction.

| type | multipliers | non-zero after quantisation | DSP | LUT multipliers | LUT adders | LUT total | weight bits | BRAM18K if stored |
|---|---|---|---|---|---|---|---|---|
| ap_fixed<16,6> | 4416 | 4400 | 4400 | 0 | 68576 | 68576 | 72736 | 4 |
| ap_fixed<12,4> | 4416 | 4348 | 4348 | 0 | 51432 | 51432 | 54552 | 3 |
| ap_fixed<10,4> | 4416 | 4147 | 4147 | 0 | 42860 | 42860 | 45460 | 3 |
| ap_fixed<8,3> | 4416 | 3899 | 0 | 249536 | 34288 | 283824 | 36368 | 2 |
| ap_fixed<6,2> | 4416 | 3408 | 0 | 122688 | 25716 | 148404 | 27276 | 2 |

rule4ml rule4ml 0.2.0 learned regressor (learned regressor, not synthesis; pynq-z2, hls4ml 1.1.0 rows, median over Vivado versions, Latency, reuse factor 1):

| type | LUT | DSP | FF | BRAM | cycles |
|---|---|---|---|---|---|
| ap_fixed<16,6> | 16182 | 30.7 | 17775 | 3.17 | 52.4 |
| ap_fixed<12,4> | 7868 | 17.2 | 10285 | 2.97 | 53.2 |
| ap_fixed<10,4> | 6152 | 13.4 | 7366 | 2.87 | 53.7 |
| ap_fixed<8,3> | 4447 | 9.5 | 4817 | 2.77 | 53.6 |
| ap_fixed<6,2> | 3243 | 3.6 | 3629 | 2.69 | 53.2 |

rule4ml disagrees with the analytic count by more than an order of magnitude in DSP (a few tens of DSPs versus several thousand multipliers), because it was trained on much smaller or more heavily pipelined networks; a 64x64 layer at reuse factor 1 needs thousands of multiplies by construction. Treat the analytic multiplier counts as the structural fact and both LUT/DSP totals as unvalidated until a synthesis run. A board-sized design would need reuse factor above 1.

## Caveats

- One trained network, one held-out set (toy scale); widths are chosen from the brief, not tuned.
- ap_fixed integer bits were taken from the brief and not re-tuned per layer; the failure at 16 bits with truncation is partly an integer/fraction split choice (ten fractional bits) and partly the rounding mode. Per-layer precision and rounding would move the threshold; they were out of scope.
- C-simulation here is the hls4ml x86 emulation with the zig/clang toolchain. Results for ap_fixed arithmetic should be identical with g++ (the ap_types are the same headers) but this was not cross-checked, since Docker was unavailable.

## Conductor note (verification)
The supplementary ap_fixed<14,6> predictions are bit-identical to ap_fixed<12,4>. This is expected, not a reused build: both
types have 8 fractional bits, and under AP_TRN/AP_WRAP no intermediate value leaves the <12,4> integer range, so truncation
is identical and wrap never fires. The coverage loss in this sweep is set by the fractional bits.
