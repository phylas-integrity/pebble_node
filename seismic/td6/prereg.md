TD.6 pre-registration (written before any quantised or fixed-point variant of the seismic MLP was evaluated).

Model: seismic MLP 23-64-64-2 (seismic_toy/ml/model.pt, 5826 parameters), outputs mu and log-variance of the damage fraction d in physical units (inputs are the already z-scored features of features.h5, outputs are not standardised). Evaluation sets: test_in odd-indexed records (250, the set behind the 96.4 percent float coverage in results_seismic.md) and test_ood (all 500 records, k_b 3e8). Interval: nominal central 90 percent Gaussian, z = 1.6449, no conformal rescaling.

Types (the same as T5.2, applied to the whole model: weights, biases, accumulators, layer results, input and output):
  reference: ap_fixed<32,12>.
  primary (AP_TRN, AP_WRAP): ap_fixed<16,6>, <12,4>, <10,4>, <8,3>, <6,2>.
  secondary (AP_RND, AP_SAT), reported separately: the same five widths.
  supplementary plain ap_fixed: <14,6>, <18,6>, <20,6>, <24,6>.
Toolchain: hls4ml 1.3.0, Vivado backend, io_parallel, Latency, reuse factor 1, PyTorch frontend, C-sim compiled with zig c++ through the g++ shim (T5.2's venv). If the build fails for this 23-input model, the fallback is a numpy fixed-point emulation, and the report states which was used for every number. The input features are cast to the model type by the generated code (T5.2 does the same); inputs reach |z| = 4.6 in test_in and 21 in test_ood, so integer widths of 2 to 4 bits saturate or wrap on the inputs; this is part of what is measured.

Perturbation to sigma ratios (definitions identical to T5.1, computed per type and per set, in real units of d):
  width = mean float32 90 percent interval width on the set; RMS sigma perturbation = RMS over the set of (sigma_q minus sigma_f); ratio_sigma = width / RMS sigma perturbation; ratio_mu = width / RMS mu perturbation.
  In addition (requested for TD.6): per record u_i = |mu_q,i minus mu_f,i| / sigma_f,i; report max u and median u.
Coverage drop = float coverage minus quantised coverage in pp, with a 95 percent record-level bootstrap (2000 resamples, seed 1234).

T5.2 rule as applied here:
  C2 (drop): a type FAILS if its 90 percent coverage is more than 3 pp below the float32 coverage of the same set.
  C1 (band): the literal T5.2 band [87, 93] percent cannot be applied as written, because the float32 model is at 96.4 percent in-dist, outside the band before any quantisation. C1 is reported literally, flagged as uninformative, and replaced by C1' (two-sided): FAIL if |coverage minus float coverage| exceeds 3 pp. The operative verdict is C2; C1' is reported alongside.
  "Narrowest type keeping coverage within the rule" = the type with the fewest total bits, over all swept types (both families and the supplementary widths), that does not fail C2, stated separately for test_in and test_ood, and for the plain (TRN, WRAP) family on its own. The first failing width walking from wide to narrow is also reported.
T5.1 statements as they apply: (a) the ratio definitions above; (b) the Spearman correlation between ratio_sigma and the drop, and between ratio_mu and the drop, over the swept types; (c) the bracket statement: the largest ratio at which the drop exceeds 3 pp and the smallest ratio above it with a drop below 3 pp, stated only if the ordering is monotone, otherwise "no single threshold".

Acceptance (adapted from test_T5_2 and test_T5_1, as in T5.2 a failed calibration is a result, not a failed acceptance):
  A1 the float32 coverage is reproduced from the saved model to 1e-9 and the ap_fixed<32,12> reference is within 0.002 of it on test_in;
  A2 all five primary and five secondary types are simulated on both sets, with finite perturbation statistics;
  A3 the verdict flags in the JSON follow the criteria above, recomputed from the saved predictions;
  A4 every ratio in the JSON equals its definition.
acceptance.passed = A1 and A2 and A3 and A4.
