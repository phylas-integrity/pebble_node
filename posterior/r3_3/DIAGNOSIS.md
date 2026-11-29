# R3.3 diagnosis (written before any refit)

rho = between-pass correlation of standardized residuals z = (y - mu)/sd of the same pebble across passes (T2.1 v2 per-pass predictions). Cluster bootstrap over pebbles, 2000 resamples, seed 20261103. Numbers: posterior/r3_3/diagnosis.json.

cal: 1050 pebbles, 5105 pebble-passes, rho = 0.1940, 95% CI [0.1666, 0.2213], CI excludes 0: True.
test: 1579 pebbles, 7710 pebble-passes, rho = 0.1921, 95% CI [0.1671, 0.2175], CI excludes 0: True.

Per pass (sd_z_seq is the sd of (y - mu_seq)/sd_seq under the independent-update filter; implied coverage uses effective n = k/(1+(k-1) rho), inflation sqrt(1+(k-1) rho), at the conformal q):

| split | pass | n | cov indep | cov seq (indep. update) | width ratio | sd z seq | n_eff | cov implied by rho |
|---|---|---|---|---|---|---|---|---|
| cal | 1 | 1034 | 0.926 | 0.926 | 1.001 | 0.878 | 1.00 | 0.886 |
| cal | 2 | 1050 | 0.910 | 0.914 | 0.992 | 0.932 | 1.68 | 0.852 |
| cal | 3 | 1050 | 0.907 | 0.905 | 0.992 | 0.943 | 2.16 | 0.821 |
| cal | 4 | 1050 | 0.903 | 0.903 | 0.989 | 0.969 | 2.53 | 0.792 |
| cal | 5 | 802 | 0.879 | 0.875 | 0.977 | 0.978 | 2.82 | 0.765 |
| cal | 6 | 119 | 0.849 | 0.857 | 0.948 | 0.970 | 3.05 | 0.741 |
| test | 1 | 1552 | 0.930 | 0.930 | 1.001 | 0.876 | 1.00 | 0.886 |
| test | 2 | 1579 | 0.913 | 0.908 | 0.992 | 0.932 | 1.68 | 0.853 |
| test | 3 | 1579 | 0.891 | 0.890 | 0.992 | 0.987 | 2.17 | 0.821 |
| test | 4 | 1579 | 0.879 | 0.874 | 0.989 | 1.023 | 2.54 | 0.793 |
| test | 5 | 1213 | 0.915 | 0.911 | 0.978 | 0.956 | 2.83 | 0.766 |
| test | 6 | 208 | 0.870 | 0.865 | 0.947 | 0.959 | 3.06 | 0.742 |

Condition (CONDUCTOR): refit only if the cal rho CI excludes 0. Result: MET, refit proceeds.
