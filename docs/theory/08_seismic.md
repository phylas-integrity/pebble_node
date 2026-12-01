# Transfer to a second domain: seismic damage

Nothing in {doc}`03_inference`, {doc}`05_calibration` or {doc}`06_fixed_point` used a property of gamma spectra. The
Gaussian head recovers conditional moments for any simulator, the conformal guarantee needs only exchangeability, and
the fixed-point bounds need only a network and a format. This chapter states that observation as a theorem, lists
the assumptions that have to be checked again in a new domain, and tests it on a seismic toy problem: inferring the
stiffness loss of a damaged storey from two accelerometers. The two tasks are TD.1, a diagnosis of why the seismic
posterior over-covers, and TD.6, a repeat of the T5.2 fixed-point sweep.

## The seismic toy problem

The simulator lives in the read-only sibling checkout `seismic_toy` (setup in `seismic_toy/results_seismic.md`). A
shear building with a base node on a soil spring of stiffness $k_b$ and five storeys is shaken by filtered random
ground motion. One storey $j \in \{1, \dots, 5\}$ loses a fraction $d$ of its stiffness, with
$d \sim \mathcal{U}(0, 0.40)$; 15 percent of records are undamaged ($d = 0$, written $j = 0$). Absolute accelerations
at base and roof are recorded with additive sensor noise of 2 percent of each channel's RMS. The features are the
log-magnitude of the roof-to-base transfer function in 20 frequency bins plus its first three peak frequencies, 23
values in all, z-scored with training statistics.

The posterior network is an MLP 23-64-64-2 with 5826 parameters whose outputs are $\mu$ and $s = \log\sigma^2$ of $d$
in physical units (`seismic/td6/prereg.md`). It is trained with the Gaussian NLL on records with $k_b = 10^9$ and
$3 \cdot 10^9$ N/m. The in-distribution test set `test_in` has $k_b = 10^9$; its 250 odd-indexed records are the
evaluation half and the even half is reserved for calibration. The out-of-distribution set `test_ood` (500 records)
has $k_b = 3 \cdot 10^8$, a softer soil than any training record.

```{figure} ../_static/img/fig_seismic.png
:name: fig-sei-overview
:alt: Left, posterior mean of the damage fraction against the true value with 90 percent intervals; right, 90 percent coverage against fixed-point bit width for two rounding families and two test sets

Left: posterior mean and nominal 90 percent interval of the float32 model against the true damage fraction, in
distribution (250 records, coverage 0.964) and out of distribution (500 records, coverage 0.740). Right: coverage
against total bits in the TD.6 sweep. Source: `seismic/td6/heldout_inputs.npz`, `seismic/td6/results_TD_6.json`.
```

## The pipeline as a map from simulators to intervals

```{prf:definition} Simulator and feature map
:label: def-sei-simulator

A *simulator* is a law $P$ of a triple $(\theta, \boldsymbol{\eta}, \mathbf{Y})$: a target $\theta \in \mathbb{R}$,
nuisance parameters $\boldsymbol{\eta}$ and raw data $\mathbf{Y}$, sampled by drawing $(\theta, \boldsymbol{\eta})$
from a prior and $\mathbf{Y}$ from the forward model. A *feature map* is a measurable
$f : \mathbf{y} \mapsto \mathbf{x} \in \mathbb{R}^p$. In the burnup domain $\theta = B$, $\boldsymbol{\eta}$ holds
cooling time and sensitivity, and $\mathbf{Y}$ is a spectrum; in the seismic domain $\theta = d$,
$\boldsymbol{\eta} = (j, k_b, \text{ground motion})$, and $\mathbf{Y}$ is a pair of acceleration records.
```

```{prf:algorithm} Amortised, calibrated, fixed-point pipeline
:label: alg-sei-pipeline

**Inputs** a simulator $P$, a feature map $f$, a level $\alpha$, a format `ap_fixed<W,I>` with rounding and
overflow modes.

**Output** an interval map $C_\alpha$ on raw data.

1. Draw a training set from $P$ and fit $(\mu_\phi, s_\phi)$ on $f(\mathbf{Y})$ by the Gaussian NLL
   ({prf:ref}`def-inf-gauss`).
2. Convert the network to the format (hls4ml); call the deployed outputs $(\tilde\mu, \tilde s)$ and
   $\tilde\sigma = e^{\tilde s / 2}$.
3. Draw $n$ calibration pairs from $P$, independent of step 1, and compute the scores
   $r_i = |\theta_i - \tilde\mu(f(\mathbf{y}_i))| / \tilde\sigma(f(\mathbf{y}_i))$ with the deployed network.
4. Run {prf:ref}`alg-cal-split` on these scores and return
   $C_\alpha(\mathbf{y}) = \tilde\mu(f(\mathbf{y})) \pm q_\alpha \tilde\sigma(f(\mathbf{y}))$.
```

The pipeline is a map from (simulator, feature map, format) to an interval map. Its single coverage statement is
domain-free.

```{prf:theorem} Coverage transfers across domains
:label: thm-sei-transfer

Let the calibration pairs of step 3 and a test pair $(\theta, \mathbf{Y})$ be exchangeable. Then, for every
simulator, every feature map, every format and every outcome of the training in step 1,

$$
\mathbb{P}\big(\theta \in C_\alpha(\mathbf{Y})\big) \ge 1 - \alpha .
$$ (eq-sei-transfer)
```

```{prf:proof}
Condition on the training data. The map $\mathbf{y} \mapsto (\tilde\mu(f(\mathbf{y})), \tilde\sigma(f(\mathbf{y})))$
is then a fixed measurable function: the fixed-point network is a deterministic composition of integer operations
({prf:ref}`alg-fx-dense`), and $\tilde\sigma = e^{\tilde s/2} > 0$ for every finite $\tilde s$. The score
$r(\mathbf{y}, \theta) = |\theta - \tilde\mu| / \tilde\sigma$ is therefore fixed independently of the calibration and
test pairs, which are exchangeable by hypothesis. {prf:ref}`thm-cal-coverage` gives {eq}`eq-sei-transfer`
conditionally on the training data, and taking expectations removes the conditioning.
```

The theorem says what does not transfer as clearly as what does. Everything that makes the interval *useful* is
outside it: sharpness, conditional coverage, robustness to shift. Three assumptions have to be checked in each new
domain.

```{prf:proposition} Insufficient features cost width, not validity
:label: prop-sei-sufficiency

For any feature map $f$ with $\mathbb{E}\theta^2 < \infty$,

$$
\mathbb{E}\big[\operatorname{Var}(\theta \mid f(\mathbf{Y}))\big] \ge \mathbb{E}\big[\operatorname{Var}(\theta \mid \mathbf{Y})\big],
$$ (eq-sei-sufficiency)

with equality if and only if $\mathbb{E}[\theta \mid \mathbf{Y}]$ is almost surely a function of $f(\mathbf{Y})$.
```

```{prf:proof}
Since $\sigma(f(\mathbf{Y})) \subseteq \sigma(\mathbf{Y})$, the law of total variance applied conditionally on
$f(\mathbf{Y})$ gives
$\operatorname{Var}(\theta \mid f(\mathbf{Y})) = \mathbb{E}[\operatorname{Var}(\theta \mid \mathbf{Y}) \mid f(\mathbf{Y})]
+ \operatorname{Var}(\mathbb{E}[\theta \mid \mathbf{Y}] \mid f(\mathbf{Y}))$. Take expectations; the second term has
expectation zero if and only if $\mathbb{E}[\theta \mid \mathbf{Y}]$ is $f(\mathbf{Y})$-measurable.
```

The analogue in entropy is {prf:ref}`thm-inf-information`. There is no reason to expect the 23
transfer-function features to be sufficient (they keep a smoothed magnitude and discard phase and the time history);
if they are not, {eq}`eq-sei-sufficiency` says the intervals are wider than an ideal posterior would give, while
{prf:ref}`thm-sei-transfer` is untouched. The remaining two assumptions are
exchangeability, which fails for `test_ood` by construction, and the no-overflow hypothesis of
{prf:ref}`thm-fx-mlp`, which depends on the ranges of the inputs and outputs in the new domain
({prf:ref}`rem-sei-units`). A fourth, softer point is the shape of the target: $d$ has an atom at $0$ and bounded
support $[0, 0.40]$, which a Gaussian head cannot represent; the conformal step is indifferent to that, the NLL fit is
not.

## Over-coverage diagnosis (TD.1)

Before any conformal step, the nominal interval $\mu \pm z\sigma$ of the float32 model covers 96.4 percent of the
250 odd `test_in` records, 6.4 pp above nominal. Let $z_i = (d_i - \mu_i)/\sigma_i$ be the standardised residual.

```{prf:proposition} Coverage of a mis-scaled Gaussian
:label: prop-sei-scale

If $z_i \sim \mathcal{N}(0, \tau^2)$, the nominal interval covers with probability
$2\Phi(z_{0.1}/\tau) - 1$, which exceeds $0.9$ if and only if $\tau < 1$.
```

```{prf:proof}
$|z_i| \le z_{0.1}$ if and only if $|z_i/\tau| \le z_{0.1}/\tau$, and $z_i/\tau$ is standard normal; the map
$\tau \mapsto 2\Phi(z_{0.1}/\tau) - 1$ is strictly decreasing and equals $0.9$ at $\tau = 1$.
```

TD.1 measures $\tau$ as the RMS of $z$: 0.704 on the odd half, so {prf:ref}`prop-sei-scale` predicts
$2\Phi(1.6449/0.704) - 1 = 0.980$, which is the 98.0 percent recorded in `seismic/td1/REPORT.md`. The ratio of mean
predicted $\sigma$ to RMSE is 1.896; the RMSE is 0.0290 and the mean $\sigma$ 0.0550. The excess is uniform: every
damage bin and every storey covers at least 90 percent, the 27 undamaged records cover 96.3 percent and removing
them leaves 96.4 percent. Sensor noise is not the cause: re-drawing the noise 30 times per record gives an RMS
noise-induced standard deviation of $\mu$ of 0.0106, 13.5 percent of the residual mean square, and the RMS predicted
$\sigma$ is 5.820 times that. The excess is already present on the training sets (99.1 and 98.7 percent coverage)
and on validation (97.0 percent), so it is a property of the fitted variance head
(`seismic/td1/results_TD_1.json`).

```{list-table} Replay of the training run: mean $\sigma$ over RMSE and 90 percent coverage by epoch (seismic/td1/REPORT.md; test columns diagnostic only)
:header-rows: 1
:name: tab-sei-epochs

* - epoch
  - train $\sigma$/RMSE
  - val $\sigma$/RMSE
  - val coverage (%)
  - test odd $\sigma$/RMSE
  - test odd coverage (%)
  - val NLL
* - 1
  - 5.907
  - 4.843
  - 99.7
  - 5.768
  - 100.0
  - 0.322
* - 16 (saved)
  - 1.979
  - 1.668
  - 97.0
  - 1.896
  - 96.4
  - $-1.492$
* - 41 (stop)
  - 1.303
  - 0.822
  - 86.7
  - 1.139
  - 86.8
  - 0.438
```

The variance head starts far too wide and contracts during training; early stopping on validation NLL keeps the epoch
16 state, where it has not yet contracted to the residual scale. The replay reproduces the published run to the last
digit of the best validation NLL ($-1.4915549755096436$).

```{prf:proposition} The NLL-optimal temperature
:label: prop-sei-temp

For fixed $(\mu_i, \sigma_i)$, the Gaussian NLL of the rescaled forecasts $\mathcal{N}(\mu_i, T^2\sigma_i^2)$ on
$n$ records is minimised over $T > 0$ uniquely at

$$
T^\star = \Big(\frac1n \sum_{i=1}^n z_i^2\Big)^{1/2}.
$$ (eq-sei-temp)
```

```{prf:proof}
Up to a constant the NLL is $g(T) = n \log T + \frac{1}{2T^2}\sum_i z_i^2$. Then
$g'(T) = n/T - T^{-3}\sum_i z_i^2$, which is negative for $T < T^\star$ and positive for $T > T^\star$.
```

This is temperature scaling {cite:p}`sei:guo2017` for a regression head. Fitted on the even half, $T^\star = 0.641$
gives 89.2 percent on the odd half (bootstrap 95 percent interval $[85.2, 92.8]$) and narrows the mean 90 percent
width from 0.181 to 0.116. The quantile-matched temperature, the 90th percentile of $|z|$ over $z_{0.1}$, is smaller,
0.604, and gives 86.8 percent. The gap is the heavy tail: the RMS of $z$ is 0.704 but its robust scale is 0.458, with
excess kurtosis 2.89, so the second moment overstates the central spread that a 90 percent interval needs. Swapping
the halves gives 93.6 and 92.0 percent; with 250 records per half, a few points of difference is sampling noise. The
conformal step of {prf:ref}`alg-sei-pipeline` repairs the same defect without a parametric assumption: over 200
random splits, the largest gap between mean coverage and nominal falls from 26.21 pp to 0.76 pp, with a conformal
factor of $q_{0.1} = 1.068$ (standard deviation 0.061) in place of 1.645 (`results/T4.1.json`).

## Quantisation sweep (TD.6)

TD.6 applies the pre-registered protocol of T5.2 unchanged in its threshold: a type fails rule C2 if its nominal 90
percent coverage is more than 3 pp below the float32 coverage of the same set. Because the float model sits at 96.4
percent, outside the T5.2 band of 87 to 93 percent, the band rule is uninformative here and a two-sided rule C1p
(fail if coverage differs from float by more than 3 pp) is reported beside it (`seismic/td6/prereg.md`). All 15
types ran through a real hls4ml 1.3.0 C simulation; the `ap_fixed<32,12>` reference gives 96.4 percent.

```{list-table} TD.6 coverage (%) and median $u = |\tilde\mu - \mu|/\sigma$ on test_in (odd half) and test_ood; float32 96.4 and 74.0 (seismic/td6/results_TD_6.json, seismic/td6/REPORT.md)
:header-rows: 1
:name: tab-sei-td6

* - type
  - in: coverage
  - in: median $u$
  - in: RMSE
  - ood: coverage
  - C2 (in)
  - C1p (in)
* - `<16,6>` TRN/WRAP
  - 80.8
  - 0.83
  - 0.0572
  - 43.6
  - FAIL
  - FAIL
* - `<12,4>` TRN/WRAP
  - 30.0
  - 3.18
  - 0.1683
  - 10.6
  - FAIL
  - FAIL
* - `<14,6>` TRN/WRAP
  - 30.0
  - 3.18
  - 0.1683
  - 4.8
  - FAIL
  - FAIL
* - `<18,6>` TRN/WRAP
  - 96.0
  - 0.219
  - 0.0337
  - 67.0
  - ok
  - ok
* - `<16,6>` RND/SAT
  - 96.0
  - 0.0264
  - 0.0287
  - 73.6
  - ok
  - ok
* - `<12,4>` RND/SAT
  - 95.2
  - 0.278
  - 0.0292
  - 78.0
  - ok
  - ok
* - `<10,4>` RND/SAT
  - 88.4
  - 0.426
  - 0.0408
  - 64.8
  - FAIL
  - FAIL
* - `<8,3>` RND/SAT
  - 100.0
  - 0.737
  - 0.0642
  - 99.4
  - ok
  - FAIL
* - `<6,2>` RND/SAT
  - 100.0
  - 1.73
  - 0.1280
  - 100.0
  - ok
  - FAIL
```

The first C2 failure, walking from wide to narrow, is at 16 bits for `AP_TRN`, `AP_WRAP` and at 10 bits for
`AP_RND`, `AP_SAT`, on both sets: the same widths as T5.2 on the burnup model. The narrowest type within C1p on both
sets is `ap_fixed<16,6,AP_RND,AP_SAT>` (test_in 96.0 percent, RMSE 0.0287, max $u$ 0.235). The C2 rule alone would
pick `ap_fixed<6,2,AP_RND,AP_SAT>` at 100 percent, with an RMSE of 0.1280 against 0.0290: it covers by being wide,
not by being right. As in T5.1, no single threshold on the ratio of width to $\sigma$ or $\mu$ perturbation separates
passing from failing types (Spearman correlation of the drop with the width-to-$\mu$ ratio $-0.576$ on `test_in`).

Two rows test {doc}`06_fixed_point` directly. On `test_in`, `<12,4>` and `<14,6>` agree in every statistic, as
{prf:ref}`prop-fx-intbits` predicts when nothing overflows (inputs reach $|z| = 4.6 < 8$). On `test_ood` they differ
(10.6 against 4.8 percent), because the inputs reach $|z| = 21.3$, beyond the `<12,4>` range of $[-8, 8)$: overflow
has occurred and the proposition no longer applies.

```{prf:remark} Physical output units and the failure widths
:label: rem-sei-units

The burnup network predicts in standardised units; the seismic network predicts $d$ and $\log\sigma^2$ in physical
units, with a mean $\sigma$ of 0.0550, that is $s \approx 2\log 0.055 = -5.8$. Two consequences follow from
{doc}`06_fixed_point`. First, the absolute errors of {prf:ref}`thm-fx-mlp` are compared with a small $\sigma$: the
truncation bias of the 64-input output layer at $F = 10$ is about $64 \cdot 2^{-11} = 0.031$ under
{prf:ref}`prop-fx-bias`, comparable with the RMSE of 0.0290, which is consistent with the median $u$ of 0.83 and the
15.6 pp drop of `<16,6>` TRN/WRAP. Second, $s = -5.8$ lies below the range of `<8,3>` ($[-4, 4)$) and `<6,2>`
($[-2, 2)$). With saturation, $\tilde s \ge -4$ forces $\tilde\sigma \ge e^{-2} = 0.135$, a 90 percent interval at
least $0.445$ wide on a target confined to $[0, 0.40]$, which is why these types cover 100 percent. Rescaling the
outputs before conversion would remove the second effect; TD.6 did not, as recorded in its limits.
```

## Out-of-distribution behaviour

```{prf:remark} The soft-soil set
:label: rem-sei-ood

`test_ood` violates exchangeability, so neither {prf:ref}`thm-sei-transfer` nor {prf:ref}`thm-cal-coverage` says
anything about it, and {eq}`eq-cal-tv` is vacuous when the input laws barely overlap. The float model covers 74.0
percent there, with mean $\sigma$ over RMSE 0.543 and an RMS standardised residual of 2235.6 against a robust scale
of 1.159 (`seismic/td1/results_TD_1.json`): a few records have absurdly small $\sigma$. The conformal correction that
repairs in-distribution coverage makes this worse: fitted in distribution it shrinks every interval
($q_{0.1} = 1.068$), and the 90 percent coverage of `test_ood` falls from 74.0 to 55.4 percent
(`results/T4.1.json`). Quantisation interacts with the shift in the same direction: the no-overflow hypothesis of
{prf:ref}`thm-fx-mlp` fails exactly on the shifted inputs, and the ratio $u$ is large even for small absolute errors
because it divides by those tiny $\sigma$ (max $u$ 237 for `<16,6>` RND/SAT, whose `test_ood` coverage 73.6 percent
is still within 0.4 pp of float). Detecting the shift is the job of the monitoring layer of {doc}`07_monitoring`,
not of the interval.
```

The amortised-inference view {cite:p}`inf:cranmer2020` makes the general point: a simulator-trained posterior is
only as valid as the overlap between simulated and real data, and calibration on simulated data
{cite:p}`cal:lei2018` certifies the network against the simulator, not against the world.

## In the code

```{list-table}
:header-rows: 1
:widths: 40 60

* - Concept
  - Implementation
* - Seismic simulator, features, float model (read-only sibling)
  - `seismic_toy/sim/`, `seismic_toy/feat/features.py`, `seismic_toy/ml/model.pt`; loaded by path in
    `seismic/td1/run.py`
* - Scale diagnosis, damage-bin and storey split, noise floor, replay, temperature ({prf:ref}`prop-sei-temp`)
  - `seismic/td1/run.py` (`scale_block`, `grp`); `seismic/td1/results_TD_1.json`; `seismic/td1/REPORT.md`
* - Clustered conformal on the seismic model ({prf:ref}`alg-sei-pipeline`, step 4)
  - `calibration/run_T4_1.py`; `results/T4.1.json` (`seismic`)
* - Fixed-point sweep, C simulation and rules C2, C1p
  - `seismic/td6/prep.py`, `seismic/td6/hls_sweep.py`, `seismic/td6/analyze.py`, `seismic/td6/prereg.md`;
    `seismic/td6/results_TD_6.json`; `seismic/td6/REPORT.md`
* - Independent verification
  - `seismic/VERIFY.md`
* - Acceptance tests
  - `tests/test_TD_1.py`, `tests/test_TD_6.py`, `tests/test_T4_1.py`
```

## Exercises

1. Check the prediction of {prf:ref}`prop-sei-scale` for the even half of `test_in` (RMS $z$ 0.641, measured
   coverage 97.2 percent) and explain the discrepancy using its robust scale and kurtosis.
2. Show that the quantile-matched temperature makes the recalibrated in-sample coverage exactly $1 - \alpha$ up to
   ties, and give a symmetric unit-variance residual law for which the NLL-optimal one over-covers.
3. Prove {prf:ref}`thm-sei-transfer` when the calibration set is drawn by clusters (one record per seed) rather than
   i.i.d. What has to be exchangeable?
4. Using {eq}`eq-fx-range` and the input ranges of `test_in` and `test_ood`, list for each of the 15 TD.6 types
   whether the input cast can overflow. Which rows of {numref}`tab-sei-td6` are explained by that list alone?
5. Propose an output scaling for the seismic network under which $\log\sigma^2$ fits `ap_fixed<8,3>`, and use
   {prf:ref}`cor-fx-scaling` to predict how the RMSE of that type should change.
6. Under covariate shift, show that importance-weighted conformal calibration {cite:p}`cal:tibshirani2019` restores
   {eq}`eq-sei-transfer` when the likelihood ratio is known. Why is it of no help for `test_ood` here?

