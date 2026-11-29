Pre-registration (written before any ap_fixed width other than the 32-bit reference was simulated).

Calibration is declared to FAIL at a given bit width if either criterion holds on the held-out set (test (a), mu 0.4 seed 3, odd pebble ids, 8,896 passes), using the nominal central 90% Gaussian interval (z = 1.645, no conformal rescaling):
  C1 (band): 90% coverage lies outside [87, 93] percent.
  C2 (drop): 90% coverage is more than 3 percentage points below the float32 coverage (88.9 percent), i.e. below 85.9 percent.
Both criteria are reported with the first width (walking from wide to narrow) that fails each. Coverage uncertainty is a pebble-clustered bootstrap (2,000 resamples). The primary sweep uses plain ap_fixed<W,I> (AP_TRN, AP_WRAP) for weights, biases, accumulators and results; a secondary sweep with AP_RND and AP_SAT is reported separately and does not change the pre-registered verdict.
