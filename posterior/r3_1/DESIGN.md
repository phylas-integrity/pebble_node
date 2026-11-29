# R3.1 design: hybrid CNN (fixed before any result)

User instruction (verbatim): "Run the hybrid CNN (T2.2 architecture + four T2.1 scalars at FC, same split/seed/budget). Verdict: NLL within 0.05 of 1.957 -> 'negative: spectra add no information at toy scale'; else 'failed: training defect suspected', open T2.2b."

Scale: toy. Spectrum model: unreconciled. Numbers are in design.json.

## T2.1 v2 input vector (posterior/t2_1_train_v2.py, feats2)

T2.1 v2 has 6 inputs: (1) asinh of the sensitivity-corrected Cs-137 rate, (2) asinh of the sensitivity-corrected Cs-134 rate (both divided by R0, the median rate, from the saved model), (3) 1/sqrt(Cs-137 net counts), (4) 1/sqrt(Cs-134 net counts), (5) pass_index/10, (6) s_meas.

The four scalars added at FC are inputs 1 to 4, i.e. the T2.1 features besides pass and s_meas (the reading of "four T2.1 scalars" that gives exactly four). s_meas is already a CNN FC input (5*(s_meas-1)). The CNN also has the attempt-3 extra scalar (log1p of raw total counts, minus 12.5).

Recorded deviation: pass_index/10 (T2.1 input 5) is NOT among the four, but it is added as one further FC input. Reason: without it the hybrid does not contain all of T2.1's information, and the verdict ("spectra add no information") would be confounded by the missing pass input. Mapping: 6 T2.1 inputs = 4 added + s_meas (already in CNN) + pass (added, recorded deviation).

## Architecture and training

- Conv stack unchanged from T2.2 attempt 3 (posterior/t2_2/common2.py CNN): conv 1-16-32, kernel 7, adaptive average pool to 16 bins, giving 512 conv features.
- FC input = 512 conv features + s_meas term + log total counts (the attempt-3 scalars) + 4 T2.1 scalars + pass = 519 inputs (attempt 3 had 514). Hidden 64, head 2 (mu, log variance).
- Same spectrum preprocessing as attempt 3 (background subtraction, division by s_meas x live x time, asinh).
- Same split (posterior/split.json), seed, 6x Poisson/sensitivity regeneration (the cached traincache3.npz, so identical spectra), 30 epochs, Adam, cosine schedule, batch 128, 12 percent hash-bucket validation hold-out from train, best-validation-epoch checkpoint (no early stop beyond the epoch cap), Gaussian NLL loss.
- The four T2.1 scalars for training rows are computed from the cached training spectra with the same ML Cs-137 fitter T2.1 v2 used for its training rows (ml_cs137), R0 taken from the saved T2.1 v2 model. For cal and test rows they are the stored template net-count columns, as T2.1 v2 eval does.
- Conformal: as T2.2 attempt 3 (cluster-equal-weight split conformal on the cal rows, alpha 0.1, finite-sample level).
- Model selection on train/cal only; one evaluation on the five test sets (posterior/testsets/); test sets, spectra_toy.h5 and existing T2.1/T2.2 outputs are not modified.

## Verdict rule

Mean over the five sensitivities of the per-sensitivity mean NLL (nats per row, burnup in GWd/tHM), the same averaging as results/T2.1.json nll_test_mean_over_five and as the T2.2 comparison (tests/test_T2_2.py, evaluate3.py). The reference is that recorded mean. If the absolute difference is within the tolerance: "negative: spectra add no information at toy scale". Otherwise: "failed: training defect suspected", and T2.2b is to be opened. The one-sided case (hybrid clearly better than reference) falls under "else" by the user's wording and is reported as such, with the sign of the delta recorded.
