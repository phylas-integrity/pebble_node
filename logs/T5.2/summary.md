# T5.2 summary
Ran: real hls4ml 1.3.0 (PyTorch frontend, Vivado backend, io_parallel, Latency, reuse 1) on the v2 MLP; compile()+predict() C-sim on the 8,896-pass held-out set for ap_fixed<16,6>,<12,4>,<10,4>,<8,3>,<6,2> (AP_TRN/AP_WRAP), a secondary AP_RND/AP_SAT sweep, a 32,12 reference, and supplementary 14/18/20/24-bit widths.
Float32 cov90 reproduced exactly: 88.87%. 32,12 reference through the toolchain: 88.88%.
Plain TRN/WRAP coverage: 16,6 83.13; 12,4 57.68; 10,4 38.85; 8,3 59.18; 6,2 79.95. Fails both pre-registered criteria already at 16,6; recovers at 18,6 (88.59).
RND/SAT: 16,6 89.16; 12,4 87.97 (ok); 10,4 83.97 (first fail); 8,3 95.28; 6,2 95.89 (over-wide, broken).
Resources: analytic (labelled, not synthesis) + rule4ml (labelled; disagrees with analytic by >10x in DSP).
Deviation: Docker engine unresponsive (HTTP 500/hang), so C++ was built with pip ziglang (clang 21.1.0, windows-gnu, libc++) behind a g++ shim; std::complex<ap_fixed> headers stubbed in generated copies. Not cross-checked with g++.
Acceptance: passed (true). tests/test_T5_2.py: 7 tests pass in ~0.3 s (with orphans harness, 8 incl. existing).
Tokens: roughly 100k. Scratch outside repo: C:\pn52v (venv, shim, generated HLS projects).
Next: lead may review hardware/t5_2/report.md; optional g++ cross-check once Docker is healthy.
