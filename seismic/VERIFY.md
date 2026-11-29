# Verification of TD.1 and TD.6 (2026-11-03)

Scope: seismic/td1 and seismic/td6 against CLOSEOUT_DESIGN.md rows TD.1 and TD.6, the T5.1/T5.2 acceptance text (hardware/t5_1/report.md, hardware/t5_2/prereg.md, plan/build_plan.py) and tests/test_TD_1.py, tests/test_TD_6.py. seismic_toy was read only. Nothing outside this file was edited; nothing committed.

## Verdict

- TD.1: PASSED. Report-only task; every headline number recomputes from seismic_toy/ml/model.pt and the test_in split; the replay matches the published run exactly; report numbers trace to results_TD_1.json; no em dashes.
- TD.6: PASSED. Real hls4ml 1.3.0 C simulation for all 15 types on both sets; pre-registration precedes every prediction file and the results JSON; T5.2 rule C2 applied unchanged; C1p is stricter than C2, not looser; acceptance A1 to A4 recomputed independently by the tests from the saved predictions.

## 1. Tests

Command: `python -m pytest tests/test_TD_1.py tests/test_TD_6.py -q -p no:cacheprovider`
Result: 11 passed in 17.08 s (TD.1: 4 tests, TD.6: 7 tests), 0 failed, 0 skipped.

## 2. Pre-registration and the rule (TD.6)

mtimes (local time, 2026-11-03): seismic/td6/prereg.md 09:24:46; weights.npz and heldout_inputs.npz 09:25:44; first log logs/TD6/sweep_ref.log 09:33:32; earliest preds/*.npz 09:33:33 (ref_wide_32_12); latest preds 09:44; results_TD_6.json 09:47:28. The pre-registration precedes every prediction file and the JSON.

Rules in prereg.md: C2 (FAIL if coverage is more than 3 pp below float32 on the same set) is the T5.2 C2 verbatim, with the float baseline of the seismic model (96.4 percent test_in, 74.0 percent test_ood) in place of the burnup model's 88.9. C1 (band [87, 93]) is reported literally and flagged uninformative because the float model is outside the band before quantisation. C1p (FAIL if |coverage minus float| exceeds 3 pp) is added alongside. The narrowest-type statement is given under C2 only (as pre-registered) and under C1p.

Judgement: faithful adaptation, not a loosening. Reasons: (a) C2, the T5.2 criterion that carries the first-failure verdict, is unchanged in threshold and direction; the first failing width under it (16 bits plain, 10 bits RND/SAT, on both sets) is the same verdict T5.2 produced on the burnup model. (b) C1p fails every type C2 fails and additionally fails types that over-cover (the 8 and 6 bit RND/SAT rows at 100 percent); it is a superset of C2's failures, so adopting it as the operative companion can only remove candidates, never admit one. (c) The literal band is still computed and printed in every table row, so nothing pre-registered was dropped. (d) The one place the report departs from the prereg wording is the "narrowest type" headline: the prereg says that statement uses C2, the report leads with C1p (ap_fixed<16,6,AP_RND,AP_SAT>, 16 bits) and reports the C2-only answer (ap_fixed<6,2,AP_RND,AP_SAT>, 6 bits, RMSE 0.1280 against float 0.0290) beside it with the reason. Since C1p is stricter this is a tightening of the headline, and both answers are in the JSON (narrowest_passing_C2 and the C1p table), so the reader can apply either.

Acceptance tests in tests/test_TD_6.py (read, not weakened): test_acceptance_passes asserts acceptance.passed is True, and that flag is computed in analyze.py from A1 and A1b and A2 and A3 and A4 (lines 145 to 156). Independently of the flag, test_float32_reproduced_and_reference recomputes A1 against seismic_toy/ml/results_seismic.json (abs 1e-9) and the 32,12 reference within 0.002; test_schema_and_types checks A2 (all ten primary and secondary types, both sets, finite statistics, bootstrap CI brackets the point); test_curve_recomputed_from_saved_predictions recomputes coverage (abs 1e-12), RMS mu perturbation, max u and median u from preds/*.npz for all 15 types; test_ratio_definitions_and_flags recomputes A3 (all three flags) and A4 (both ratios) and the first_fail table. Each of these would fail on its own if the corresponding acceptance condition failed. One weak line: test_preregistered_before_results ends its JSON check with `or True`, so only the prereg-before-predictions order is enforced by the test (the JSON order was verified by hand above and holds). This is not an acceptance criterion and is noted, not changed.

## 3. Spot-checks against raw files

- hls4ml C-sim coverage, test_in (records 0 to 249 of heldout_inputs.npz, z = 1.6448536269514722, no rescaling), recomputed from preds/*.npz: ap_fixed<16,6> 0.808 (JSON 0.808, report 80.8 percent); ap_fixed<16,6,AP_RND,AP_SAT> 0.960 (JSON 0.960, report 96.0 percent). The float32 columns stored in heldout_inputs.npz give 0.964, equal to the published 0.964.
- TD.1 sigma/RMSE on the odd half, recomputed by loading model.pt with seismic_toy/ml/amortized.py and A.predict on test_in: mean sigma / RMSE = 1.8956123853447222 (report 1.896), RMSE 0.029028240910449494 (report 0.0290), coverage 0.964.
- TD.1 recalibrated coverage: T fitted on the even half as RMS standardised residual = 0.6410152598001262, odd-half coverage with sigma scaled by T = 0.892 (report 89.2 percent, JSON 0.892, bootstrap CI [85.2, 92.8]).
- hls4ml path was real: logs/TD6/sweep_ref.log and sweepA to sweepD show hls4ml "Interpreting Model" output for the 23-64-64-2 topology and C-sim wall times (ref ap_fixed<32,12> 189.4 s, max|dmu| 9.6e-5; ap_fixed<16,6> 384.9 s, max|dmu| 0.099; <12,4> 0.88; <10,4> 1.35). The project directories C:/pn52v/prj_td6/<tag>/ exist for all 15 tags, each with build_lib.sh and a compiled firmware/pn-<stamp>.so. results_TD_6.json has emulation_used = False and the fallback branch in hls_sweep.py raises instead of emulating. Caveat: the 15 per-type files logs/TD6/build_<tag>.log are 0 bytes because hls_sweep.py writes the captured stdout of build_lib.sh and the shim printed nothing; the build evidence is the .so files, the sweep logs and the predictions, not those files.

## 4. Orphans and em dashes

`from tools.orphans import orphans`: seismic/td1/REPORT.md against results_TD_1.json returns []; seismic/td6/REPORT.md against results_TD_6.json returns []. No U+2014 in either REPORT.md or in seismic/td6/prereg.md.

## 5. TD.1 claim check

Replay (seismic/td1/run.py, replay()): same code path as seismic_toy/ml/amortized.py train(): torch.manual_seed(P.TORCH_SEED = 0), the same torch.Generator seed for the batch permutation, Adam lr 1e-3, batch 128, patience 25, max 400 epochs, train sets train_kb1e9 + train_kb3e9 (3000 rows), val 300. The published run had retrain = None (no seed+1 retrain), epochs_run 41, best_val_nll -1.4915549755096436; the replay reproduces 41 epochs, best epoch 16, and the identical best val NLL to the last digit, so replay_matches_published is True on the evidence, not by assertion. Epoch 41 is the epoch at which the patience stop fired (16 + 25); the report's table takes the model state after that epoch, where test-odd sigma/RMSE is 1.139 and coverage 86.8 percent (JSON at_last_epoch: 1.139389541178904, 0.868).

Phrasing: the report says "the dominant cause is an under-contracted variance head at the early-stopping point" and in the same sentence names the heavy-tailed residual (RMS z 0.704 against robust 0.458) as the second contributor; it marks the test-odd columns of the epoch table as diagnostic and not used for selection; the Limits section states one model, one seed. That matches the evidence: the trajectory shows the ratio contracting monotonically from 5.907 (epoch 1) through 1.979 (epoch 16, train) to 1.303 (epoch 41) while val NLL rises from -1.49 to +0.44, i.e. the saved checkpoint stops before the variance head reaches the residual scale, and continuing would over-correct (86.8 percent, below nominal), so the claim is a statement about where on the trajectory the checkpoint sits, not a recommendation. One wording point: the report says the replay used the "same code, seed and thread settings"; neither run.py nor amortized.py sets a thread count explicitly, so "thread settings" is unsupported as written, although the bit-identical val NLL makes it moot.

## Numbers for the commit messages

TD.1: 4 tests pass; sigma/RMSE 1.896 (1.8956123853447222), RMSE 0.0290, coverage 96.4 percent; T = 0.641 on the even half gives 89.2 percent on the odd half; replay 41 epochs, best 16, best val NLL -1.4915549755096436 identical to published; epoch-41 ratio 1.139, coverage 86.8 percent.
TD.6: 7 tests pass; 15 ap_fixed types, real hls4ml 1.3.0 C-sim, emulation_used False; prereg 09:24:46 precedes first prediction 09:33:33 and JSON 09:47:28; test_in ap_fixed<16,6> 80.8 percent (recomputed 0.808), ap_fixed<16,6,AP_RND,AP_SAT> 96.0 percent (recomputed 0.960), float 96.4; first C2 failure 16 bits plain and 10 bits RND/SAT on both sets; narrowest type under C1p on both sets ap_fixed<16,6,AP_RND,AP_SAT>; orphans [] for both reports.
