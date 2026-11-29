# T3.1 multi-pass sequential update: design (fixed before any evaluation)

Data. Held-out pebbles = the (run_id, pebble_id) keys of posterior/split.json "test" rows. For each, the FULL pass history is taken from
features_v2.h5 (fields y = burnup after the pass, pass_index, run_id, pebble). Pebble-passes with y outside [1, 200] GWd/tHM (the T1.1
table validity range, also the T2.1 training label range) get no spectrum and no estimate: the filter only predicts through that pass,
and they are excluded from all metrics. Spectra: measurement/gen_spectra.gen_spectra_nb (HPGe 1024 bins, count 20 s, default background),
estimator peaks.ml_cs137 at the logged cooling, live fraction gen_spectra.mu_nb, exactly as posterior/testsets.py and t2_1_train_v2.py.
Per pebble: one sensitivity s ~ U[0.85, 1.15] shared over its passes, one check-source reading s_meas = s(1 + N(0, 0.02)) shared over
its passes; per pass: cooling ~ U[6, 72] h (the toy range) and fresh Poisson noise. Fixed seed 31000. <= 10k spectra.
The T2.1 attempt-2 model (posterior/t2_1_model_v2.pt) is loaded as is, not retrained: per pass mu_k, sd_k (feats2 inputs, R0 from the checkpoint).

Prior. State B_k = burnup after pass k, B_0 = 0, B_k = B_{k-1} + D_k, D_k ~ N(m_k, v_k) independent across passes. m_k, v_k = sample mean
and variance of the increments D_k = y_k - y_{k-1} over the TRAINING pebbles (keys of split.json "train" rows), full histories from
features_v2.h5, passes 1..6 (a pass with fewer than 50 training increments would be pooled with the one before; none expected).
Not used: any test pebble.

Likelihood construction (chosen before evaluation). The T2.1 output p(B | x_k, k) is an amortised posterior = L(x_k | B) * p_train(B | k)
up to normalisation. p_train(B | k) is approximated by a Gaussian N(a_k, w_k^2) with a_k, w_k the mean and sd of the burnup labels of the split
"train" rows at pass k (this is the label distribution T2.1 trained on). Gaussian division:
  prec_L = 1/sd_k^2 - 1/w_k^2 ,  l_k = (mu_k/sd_k^2 - a_k/w_k^2) / prec_L ,  var_L = 1/prec_L.
Safeguard: if prec_L < 0.5/sd_k^2 the raw (mu_k, sd_k) is used instead (the count of such rows is reported). The simple alternative of
using the posterior as the likelihood unchanged (double counting the training prior) is NOT the reported method.
Scale tests of this approximation: a_k/w_k are tens of GWd/tHM against sd_k of about 2, so the correction is small; it is reported as is.

Filter. Predict: (M, P) = (m_prev + m_k, P_prev + v_k), (m_1, v_1) at k=1. Update: 1/P' = 1/P + 1/var_L, mean' = P'(M/P + l_k/var_L).
At a pass without an estimate only the predict step runs. The prior's own Gaussian error at pass k is part of P. No smoothing.

Intervals. q = conformal_q of results/T2.1.json (1.5826), the T2.1 split-conformal factor on |y - mu|/sd.
Independent: mu_k +- q sd_k (exactly the T2.1 interval). Sequential: mu_seq,k +- q sd_seq,k with the same q. q is NOT refitted
for the sequential interval (no calibration pebbles are generated here; the 10k spectra cap). Coverage of both is therefore a test of
whether the Gaussian independent-pass assumption holds, and a failure is reported as a failure.

Metrics (pass-wise 1..6 and pooled over pebble-passes). Width = 2 q sd. Width ratio = mean sequential width / mean independent width
(ratio of means within a pass), with a pebble-clustered bootstrap CI (2000 resamples of test pebbles, seed 3101). Coverage with the same
bootstrap CI. Acceptance: (a) the width-ratio CI at passes 2..6 and pooled is reported; the reduction is "supported" where the CI upper
bound is < 1; (b) sequential coverage within [0.87, 0.93] pooled and at each pass 1..6 (pass 1 is identical to independent by construction);
passed = (b) and the pooled ratio CI upper < 1.

Decision vs 160 GWd/tHM. Truth: discharge-eligible iff y >= 160. PRIMARY rule (fixed now): decide "discharge" iff the 90% lower bound
(mu - q sd) > 160. Secondary (reported only): the mean rule, mu > 160. False-discharge rate = P(decide discharge | y < 160),
false-reload rate = P(decide keep | y >= 160), both per pebble-pass pooled and per pass, pebble-bootstrap CIs, independent vs sequential.
Also the total misclassification rate.
Known limitation (stated, not corrected): s_meas and s are shared across a pebble's passes so the per-pass errors are positively correlated,
and the increment independence is an approximation; both make the sequential posterior overconfident. The coverage numbers measure this.
