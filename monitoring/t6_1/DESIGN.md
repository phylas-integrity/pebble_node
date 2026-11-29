# T6.1 monitoring design (written before any result was computed)

Monitored fault: a step change in true detector sensitivity (+3, +5, +10 percent) that the check source has not yet re-measured.
Between check-source readings the system uses the last measured sensitivity s_meas (true sensitivity at the check times (1 + 2 percent Gaussian reading noise), as in T2.1).

Statistic. For each pebble, x = net_cs137_tmpl / (s_meas * live_fraction), the sensitivity-normalised Cs-137 rate (count time is the constant 20 s).
Reference model (in control, no burnup estimate and no true burnup used): the pass-conditional mean m_p and sd sd_p of x over the T2.1 training split
(measurement/spectra_toy.h5 rows listed in posterior/split.json "train"), built with the same pipeline at nominal s = 1 and s_meas = s(1 + 2% noise)
(20 independent noise draws per row). Residual z = (x - m_p)/sd_p. The sd_p contains burnup spread, counting noise, template-fit noise and s_meas error.
This is a deliberately weak per-pebble statistic (burnup spread dominates at 0.1 to 0.5 relative sd per pass), so a 5 percent shift is a fraction of one sd per pebble.

Count model (stated deviation from running spectra). Stream pebbles are resampled from the cal+test split rows (not the train rows). For a row, the
noiseless sensitivity-normalised expectation is r = true_cs137_peak_hpge/(s_row * live_fraction). A simulated count at true sensitivity s is
n = t + b(t) + N(0, v(t)), t = r s live, where the bias b and variance v are linear in t, fitted by least squares on the 10,000 generated spectra
(n_tmpl - true_peak). This replaces generating spectra for every simulated pebble; no new spectra are generated.

CUSUM. Two-sided, C+ = max(0, C+ + z - k), C- = max(0, C- - z - k); alarm when either exceeds h. k = 0.5 * (mean z shift produced by a 5 percent step,
over the pass mix); design offset 5 percent, same k for every cadence and throughput. Alarm = extra check-source reading, so CUSUM and s_meas reset (a fresh
2 percent reading), the periodic schedule continues. Each periodic check also resets CUSUM and s_meas.

Choosing h (in-control streams only, no offset). For each (cadence, throughput) simulate N_sel in-control days (stream starts at a check; checks every
8 h/24 h/1 h; pebbles per interval = round(throughput*interval/24)), over a grid of h, and take the smallest grid h whose alarm rate is <= 0.08 per day
(margin under the 0.1 target). FPR is then re-estimated on independent in-control days at that h (validation seed), reported as alarms/day with exact
Poisson 95 percent CI, and as the Wilson CI of the fraction of days with >= 1 alarm.

TPR and delay. A step of +3, +5, +10 percent in true sensitivity starts at a pebble uniform over the interval after a check; it persists until the next
periodic check re-measures s (false alarms before onset reset the monitor and take a fresh reading). True positive = CUSUM alarm at or after onset and before
the interval ends; delay = pebbles from onset (first elevated pebble = 1) to alarm, among true positives; TPR with Wilson 95 percent CI; delay mean with a
bootstrap 95 percent CI (2000 resamples). Misses (check source finds the shift at the next reading) count as non-detections by the CUSUM.

Acceptance. Named cadence = the least frequent cadence whose 5 percent TPR >= 0.95 and validated FPR upper 95 percent bound <= 0.1/day at BOTH 1,020 and
3,800 pebbles/day; otherwise reported "not achievable". Scale: toy.
