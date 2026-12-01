# Calibration, coverage and distribution shift

{doc}`03_inference` produced a Gaussian posterior $\mathcal{N}(\mu_\theta(\mathbf{x}), \sigma_\theta^2(\mathbf{x}))$
whose mean and variance are, at best, the conditional moments of burnup. An operator does not need a density; they
need an interval that contains the true burnup nine times out of ten. This chapter makes that requirement precise,
proves that split conformal prediction meets it in finite samples under exchangeability, explains what it cannot
deliver (coverage conditional on the input) and what breaks it (distribution shift), and states how the repository
estimates coverage with confidence intervals.

Throughout, $\alpha \in (0, 1)$ is the miscoverage level, $z_\alpha := \Phi^{-1}(1 - \alpha/2)$ the two-sided
Gaussian quantile ($z_{0.1} = 1.6449$), and $(\mathbf{X}, B)$ a feature vector and burnup drawn from a population
that will be specified each time.

## Coverage and calibration

```{prf:definition} Prediction set and marginal coverage
:label: def-cal-coverage

A *prediction set* is a map $C$ from inputs to subsets of $\mathbb{R}$; it may depend on random calibration data
$\mathcal{D}$. For a test pair $(\mathbf{X}, B)$, the *marginal coverage* of $C$ is

$$
\mathbb{P}\left( B \in C(\mathbf{X}) \right),
$$ (eq-cal-coverage)

the probability being taken jointly over $\mathcal{D}$ and $(\mathbf{X}, B)$. The set has *coverage at level*
$1 - \alpha$ if {eq}`eq-cal-coverage` is at least $1 - \alpha$.
```

```{prf:definition} Conditional and group-conditional coverage
:label: def-cal-conditional

$C$ has *conditional coverage* at level $1 - \alpha$ if
$\mathbb{P}(B \in C(\mathbf{X}) \mid \mathbf{X} = \mathbf{x}) \ge 1 - \alpha$ for almost every $\mathbf{x}$. For a
grouping $G(\mathbf{X})$ with finitely many values (for example, the detector sensitivity bin), it has
*group-conditional coverage* if $\mathbb{P}(B \in C(\mathbf{X}) \mid G(\mathbf{X}) = g) \ge 1 - \alpha$ for every $g$.
```

Marginal coverage averages over the input population. A procedure can cover 99 percent of nominal pebbles and 50
percent of pebbles measured with a degraded detector and still be marginally valid at 90 percent if degraded
measurements are rare. Keeping this distinction in view is the main point of the chapter.

```{prf:definition} Calibrated family of intervals
:label: def-cal-calibrated

A family $\{C_\alpha\}_{\alpha \in (0,1)}$ of prediction sets is *marginally calibrated* if
$\mathbb{P}(B \in C_\alpha(\mathbf{X})) = 1 - \alpha$ for every $\alpha$. For the Gaussian head the natural family is
$C_\alpha(\mathbf{x}) = [\mu_\theta(\mathbf{x}) - z_\alpha \sigma_\theta(\mathbf{x}),\
\mu_\theta(\mathbf{x}) + z_\alpha \sigma_\theta(\mathbf{x})]$; a *reliability diagram* plots the empirical coverage
of $C_\alpha$ against $1 - \alpha$.
```

```{prf:definition} Probability integral transform
:label: def-cal-pit

Let $F_\mathbf{x}$ be the distribution function of the forecast $q(\cdot \mid \mathbf{x})$. The *probability integral
transform* (PIT) of an outcome is $Z = F_\mathbf{X}(B)$. For the Gaussian head,
$Z = \Phi\big((B - \mu_\theta(\mathbf{X})) / \sigma_\theta(\mathbf{X})\big)$.
```

```{prf:proposition} The true posterior has uniform PIT
:label: prop-cal-pit

If $q(\cdot \mid \mathbf{x}) = p(\cdot \mid \mathbf{x})$ and $F_\mathbf{x}$ is continuous for almost every
$\mathbf{x}$, then $Z \sim \mathcal{U}(0, 1)$, and $Z$ is independent of $\mathbf{X}$.
```

```{prf:proof}
For continuous $F$ and $B \sim F$, $\mathbb{P}(F(B) \le u) = u$ for $u \in (0, 1)$: by continuity the set
$\{b : F(b) = u\}$ is non-empty and closed; let $b_u$ be its largest element. Since $F$ is non-decreasing,
$\{F(B) \le u\} = \{B \le b_u\}$, which has probability $F(b_u) = u$. Applied conditionally,
$\mathbb{P}(Z \le u \mid \mathbf{X} = \mathbf{x}) = u$ for almost every $\mathbf{x}$. A conditional law that does not
depend on $\mathbf{x}$ is the marginal law, and $Z$ is independent of $\mathbf{X}$.
```

The central interval $C_\alpha$ contains $B$ exactly when $|2Z - 1| \le 1 - \alpha$, so a uniform PIT is the same as
a calibrated family of central intervals. The converse of {prf:ref}`prop-cal-pit` is false.

```{prf:remark} Calibration is not sharpness
:label: rem-cal-sharpness

The forecast that ignores $\mathbf{x}$ and reports the prior $p(B)$ has $Z = F_B(B) \sim \mathcal{U}(0, 1)$, so it is
perfectly calibrated and useless. Proper scoring rules separate the two: the log score of the prior is $H(B)$, and the
log score of the posterior is $H(B \mid \mathbf{X}) \le H(B)$ ({prf:ref}`thm-inf-recovery`). The working principle
is to maximise sharpness subject to calibration (Gneiting and Raftery, cited in {doc}`03_inference`).
```

```{prf:definition} Interval score
:label: def-cal-is

For an interval $[l, u]$ at nominal level $1 - \alpha$ and outcome $b$,

$$
\mathrm{IS}_\alpha(l, u; b) = (u - l) + \frac{2}{\alpha}(l - b)\,\mathbf{1}\{b < l\} + \frac{2}{\alpha}(b - u)\,\mathbf{1}\{b > u\}.
$$ (eq-cal-is)
```

The interval score is proper for the pair of quantiles at levels $\alpha/2$ and $1 - \alpha/2$
(Gneiting and Raftery, cited in {doc}`03_inference`): it charges width and penalises misses in proportion to their distance. It is reported in
`results/T4.1.json` together with the CRPS of {prf:ref}`rem-inf-crps`.

## Split conformal prediction

Conformal prediction {cite:p}`cal:vovk2005` turns any score into an interval with finite-sample marginal coverage.
The split variant {cite:p}`cal:lei2018,cal:angelopoulos2021` uses a calibration set disjoint from the training set.

```{prf:definition} Exchangeability
:label: def-cal-exch

Random elements $V_1, \dots, V_m$ are *exchangeable* if
$(V_1, \dots, V_m) \overset{d}{=} (V_{\pi(1)}, \dots, V_{\pi(m)})$ for every permutation $\pi$ of
$\{1, \dots, m\}$. Independent and identically distributed elements are exchangeable.
```

For the Gaussian head the *nonconformity score* is the normalised residual

$$
r(\mathbf{x}, b) = \frac{|b - \mu_\theta(\mathbf{x})|}{\sigma_\theta(\mathbf{x})} .
$$ (eq-cal-score)

```{prf:algorithm} Split conformal prediction with a normalised score
:label: alg-cal-split

**Inputs** a trained network $(\mu_\theta, \sigma_\theta)$ whose training did not use the calibration data;
calibration pairs $(\mathbf{x}_i, b_i)$, $i = 1, \dots, n$; a level $\alpha$.

**Output** an interval map $C_\alpha$.

1. For $i = 1, \dots, n$ compute $r_i = r(\mathbf{x}_i, b_i)$ by {eq}`eq-cal-score`.
2. Let $k = \lceil (n + 1)(1 - \alpha) \rceil$. If $k \le n$, set $q_\alpha$ to the $k$-th smallest of
   $r_1, \dots, r_n$; otherwise set $q_\alpha = +\infty$.
3. Return $C_\alpha(\mathbf{x}) = [\mu_\theta(\mathbf{x}) - q_\alpha \sigma_\theta(\mathbf{x}),\
   \mu_\theta(\mathbf{x}) + q_\alpha \sigma_\theta(\mathbf{x})]$.
```

Since $b \in C_\alpha(\mathbf{x})$ if and only if $r(\mathbf{x}, b) \le q_\alpha$, coverage is a statement about one
score against the order statistics of the others. The next lemma removes the asymmetry between the test score and the
calibration scores.

```{prf:lemma} Inserting the test score
:label: lem-cal-insert

Let $r_1, \dots, r_n, r_{n+1}$ be real numbers, $1 \le k \le n$, $\hat q_n$ the $k$-th smallest of
$r_1, \dots, r_n$, and $\hat q_{n+1}$ the $k$-th smallest of $r_1, \dots, r_{n+1}$. Then

$$
r_{n+1} \le \hat q_n \iff r_{n+1} \le \hat q_{n+1}.
$$ (eq-cal-insert)
```

```{prf:proof}
Let $a_1 \le \dots \le a_n$ be the sorted $r_1, \dots, r_n$ and $a_0 = -\infty$, so $\hat q_n = a_k$. If
$r_{n+1} > a_k$, the $k$ smallest of the $n+1$ values are $a_1, \dots, a_k$, so $\hat q_{n+1} = a_k < r_{n+1}$ and
both sides of {eq}`eq-cal-insert` are false. If $r_{n+1} \le a_k$, the values $a_1, \dots, a_{k-1}, r_{n+1}$ are
all at most $a_k$ and are $k$ of the $n+1$ values, so they are the $k$ smallest; hence
$\hat q_{n+1} = \max(a_{k-1}, r_{n+1}) \ge r_{n+1}$ and both sides are true.
```

```{prf:theorem} Marginal coverage of split conformal prediction
:label: thm-cal-coverage

Let the calibration pairs and the test pair $(\mathbf{X}_{n+1}, B_{n+1})$ be exchangeable, and let the score function
be fixed independently of them. Then the interval of {prf:ref}`alg-cal-split` satisfies

$$
1 - \alpha \ \le\ \mathbb{P}\left( B_{n+1} \in C_\alpha(\mathbf{X}_{n+1}) \right).
$$ (eq-cal-lower)

If moreover the scores are almost surely distinct and $\alpha \ge 1/(n+1)$, then

$$
\mathbb{P}\left( B_{n+1} \in C_\alpha(\mathbf{X}_{n+1}) \right) \ \le\ 1 - \alpha + \frac{1}{n+1}.
$$ (eq-cal-upper)
```

```{prf:proof}
Write $R_i = r(\mathbf{X}_i, B_i)$ for $i = 1, \dots, n+1$. A fixed function applied coordinatewise preserves
exchangeability, so $R_1, \dots, R_{n+1}$ are exchangeable. If $k > n$ then $q_\alpha = \infty$ and the coverage is
1, so assume $k \le n$. By {prf:ref}`lem-cal-insert`,

$$
\{ B_{n+1} \in C_\alpha(\mathbf{X}_{n+1}) \} = \{ R_{n+1} \le q_\alpha \} = \{ R_{n+1} \le \hat Q \},
$$

where $\hat Q$ is the $k$-th smallest of all $n+1$ scores. $\hat Q$ is a symmetric function of $(R_1, \dots, R_{n+1})$.
For any $i$, let $\tau$ be the transposition of $i$ and $n+1$; exchangeability gives
$(R_1, \dots, R_{n+1}) \overset{d}{=} (R_{\tau(1)}, \dots, R_{\tau(n+1)})$, and applying the map
$\mathbf{r} \mapsto \mathbf{1}\{ r_{n+1} \le \hat Q(\mathbf{r}) \}$ to both sides yields
$\mathbb{P}(R_{n+1} \le \hat Q) = \mathbb{P}(R_i \le \hat Q)$. Averaging over $i$,

$$
\mathbb{P}(R_{n+1} \le \hat Q) = \frac{1}{n+1}\, \mathbb{E}\left[ \#\{ i \le n+1 : R_i \le \hat Q \} \right].
$$ (eq-cal-average)

At least $k$ of the $n+1$ scores are at most their own $k$-th smallest value, so the count in {eq}`eq-cal-average` is
at least $k$, and the probability is at least $k/(n+1) \ge 1 - \alpha$. This proves {eq}`eq-cal-lower`. If the
scores are almost surely distinct, exactly $k$ of them are at most $\hat Q$, so the probability equals $k/(n+1)$.
Since $k < (n+1)(1 - \alpha) + 1$, it is less than $1 - \alpha + 1/(n+1)$, which proves {eq}`eq-cal-upper`.
```

The guarantee is distribution free: it holds for every joint law and every network, however poor. A poor network
gives wide intervals, not invalid ones. It is also *marginal* over the calibration draw. The next result describes
the coverage of one fixed calibration set.

```{prf:proposition} Coverage conditional on the calibration set
:label: prop-cal-beta

Under the assumptions of {prf:ref}`thm-cal-coverage`, let the pairs be i.i.d. and let the score have a continuous
distribution function $F$. Then the conditional coverage given the calibration data,
$\gamma = \mathbb{P}(R_{n+1} \le q_\alpha \mid R_1, \dots, R_n) = F(q_\alpha)$, has the
$\mathrm{Beta}(k, n + 1 - k)$ distribution with $k = \lceil (n + 1)(1 - \alpha) \rceil \le n$.
```

```{prf:proof}
$U_i = F(R_i)$, $i \le n$, are i.i.d. $\mathcal{U}(0, 1)$ by the argument of {prf:ref}`prop-cal-pit`, and $F$ is
non-decreasing, so $F(q_\alpha)$ is the $k$-th order statistic $U_{(k)}$ (almost surely). The $k$-th order statistic
of $n$ i.i.d. uniforms has density $\frac{n!}{(k-1)!\,(n-k)!} u^{k-1} (1-u)^{n-k}$, the $\mathrm{Beta}(k, n-k+1)$
density.
```

With $n = 1050$ and $\alpha = 0.1$, $k = 946$ and $\gamma \sim \mathrm{Beta}(946, 105)$, with mean 0.9001 and
standard deviation 0.0092. A single calibration set therefore fixes the realised coverage only to within about one
percentage point, before any test-set noise is added.

```{prf:remark} Conformal quantile versus Gaussian quantile
:label: rem-cal-q-vs-z

If the network were the true posterior and the posterior were Gaussian, the scores {eq}`eq-cal-score` would be
distributed as $|N(0,1)|$ and $q_\alpha \to z_\alpha$ as $n \to \infty$. In general $q_\alpha$ is the empirical
$(1-\alpha)$ quantile of the observed scores, and the ratio $q_\alpha / z_\alpha$ is a global rescaling of
$\sigma_\theta$ that corrects a variance head which is too wide ($q_\alpha < z_\alpha$) or too narrow
($q_\alpha > z_\alpha$), together with any error in the assumed Gaussian tail shape. It cannot correct a variance head
that is wrong in a way that depends on $\mathbf{x}$; that is the conditional problem of the next section.
```

```{prf:example} T2.1 in distribution
:label: ex-cal-t21

`posterior/t2_1_train_v2.py` computes {eq}`eq-cal-score` on the calibration rows of `posterior/split.json`, keeps
one random row per pebble (1050 pebbles, so the scores are independent across pebbles) and takes
$k = \lceil 1051 \cdot 0.9 \rceil = 946$. The result is $q_{0.1} = 1.5826$ (`results/T2.1.json`, `fit.conformal_q`),
below $z_{0.1} = 1.6449$: the variance head is slightly too wide at the 90 percent level. On the held-out test set at
$s = 1.00$ (2071 rows), the Gaussian interval covers 0.9025 and the conformal interval 0.8923. The acceptance rule of
T2.1 requires the conformal coverage to lie in $[0.87, 0.93]$ at all five test sensitivities; it does
(0.8745, 0.8947, 0.8923, 0.9169, 0.8996 at $s = 0.70, 0.85, 1.00, 1.15, 1.30$).
```

```{prf:remark} Where the assumptions bend in the code
:label: rem-cal-assumptions

Three departures from the hypotheses of {prf:ref}`thm-cal-coverage` are present and recorded. (i) Passes of the same
pebble are dependent, so rows are not exchangeable; T2.1 restores independence by sampling one row per pebble, while
T2.2 and R3.1 weight every row by the inverse size of its pebble cluster and use the level
$(1 - \alpha)(1 + 1/n_c)$ with $n_c = 1050$ clusters (`posterior/t2_2/evaluate3.py`), a heuristic extension that the
theorem as proved does not cover. (ii) In T2.1 the calibration rows also select the width and the stopping epoch, so
the score function is not strictly independent of the calibration data. (iii) The test sets hold $s$ fixed, whereas
the calibration rows carry per-pebble sensitivities drawn log-normally with standard deviation 0.08 and restricted to
$[0.85, 1.15]$ (`SIG_SENS` in `measurement/gen_spectra.py`, `posterior/make_split.py`), so the test rows at a given
$s$ are not exchangeable with the calibration rows. Point (iii) is the subject of the rest of the chapter.
```

The repository checks the averaged statement of {prf:ref}`thm-cal-coverage` directly in T4.1
(`calibration/run_T4_1.py`): 200 random pebble-cluster splits of a pool into calibration and evaluation halves, with
the mean held-out coverage after conformal calibration required to lie within 1 percentage point of nominal at levels
50 to 98 percent. For the sibling pebble model's stored predictions the largest gap is 0.11 pp after calibration and
1.92 pp before; for the seismic model of {doc}`08_seismic` it is 0.76 pp after and 26.21 pp before, where the variance
head was too wide and the conformal factor is 1.068 against $z_{0.1} = 1.645$ (`results/T4.1.json`).

## Conditional coverage and its limits

```{prf:remark} Distribution-free conditional coverage is impossible
:label: rem-cal-impossible

Suppose a procedure has conditional coverage ({prf:ref}`def-cal-conditional`) at level $1 - \alpha$ for every joint
distribution of $(\mathbf{X}, B)$. Then, for any distribution and any non-atom $\mathbf{x}$ of the law of
$\mathbf{X}$, the expected Lebesgue measure of $C(\mathbf{x})$ is infinite {cite:p}`cal:barber2021`. Finite-width
intervals with exact conditional guarantees therefore require assumptions about the distribution; split conformal
offers only {eq}`eq-cal-lower`.
```

Group-conditional coverage over finitely many groups is attainable: run {prf:ref}`alg-cal-split` separately on the
calibration points of each group (the Mondrian construction of {cite}`cal:vovk2005`). Within each group the
calibration and test scores are exchangeable, and {prf:ref}`thm-cal-coverage` applies group by group, at the cost of
smaller $n$ per group.

The sensitivity-blind baseline of T4.2 shows why marginal validity is not enough. It is the T2.1 architecture with
$s_\mathrm{meas}$ removed and raw rates as inputs, calibrated the same way ($q_{0.1} = 1.4539$). Its coverage
at the training-range sensitivities is 0.6127 at $s = 0.85$, 0.9377 at $s = 1.00$ and 0.7489 at $s = 1.15$
(`results/T4.2.json`). Averaged over the calibration mixture of $s$ these errors cancel and the marginal guarantee
holds, but at every fixed $s$ the interval is wrong: too wide at the centre of the range, where the
sensitivity spread it has absorbed is absent, and too narrow at the edges, where its mean is biased.

## Distribution shift

```{prf:definition} Covariate shift and nuisance shift
:label: def-cal-shift

Let calibration pairs follow $P$ and test pairs follow $Q$. The shift is a *covariate shift* if
$Q(\mathbf{x}, b) = Q_\mathbf{X}(\mathbf{x})\, P(b \mid \mathbf{x})$: only the input marginal changes. A shift in the
nuisance prior, $p(\boldsymbol{\eta}) \to p'(\boldsymbol{\eta})$ with the simulator unchanged, is a covariate shift
if the shifted components of $\boldsymbol{\eta}$ are functions of $\mathbf{x}$; otherwise it changes
$p(B \mid \mathbf{x})$ through {eq}`eq-inf-marginal`.
```

For the model of T2.1 the input contains $s_\mathrm{meas}$, so a change in the sensitivity of the station is, up to
the 2 percent check-source error, a covariate shift. For the sensitivity-blind model it is not: $s$ is a marginalised
nuisance, and fixing it at $0.70$ changes the conditional law of $B$ given the input.

```{prf:proposition} Coverage under shift
:label: prop-cal-tv

Fix the calibration data, and so the set $C$. For any two laws $P$ and $Q$ of $(\mathbf{X}, B)$,

$$
\left| Q\big(B \in C(\mathbf{X})\big) - P\big(B \in C(\mathbf{X})\big) \right| \le \mathrm{TV}(P, Q),
$$ (eq-cal-tv)

where $\mathrm{TV}(P, Q) = \sup_A |P(A) - Q(A)|$. Under covariate shift, $\mathrm{TV}(P, Q) = \mathrm{TV}(P_\mathbf{X},
Q_\mathbf{X})$.
```

```{prf:proof}
The event $A = \{(\mathbf{x}, b) : b \in C(\mathbf{x})\}$ is measurable, and $|Q(A) - P(A)| \le \mathrm{TV}(P, Q)$ by
definition. Under covariate shift, write $c(\mathbf{x}) = P(A_\mathbf{x} \mid \mathbf{x}) \in [0, 1]$ for the
section $A_\mathbf{x} = C(\mathbf{x})$; then $P(A) = \int c\, \mathrm{d}P_\mathbf{X}$, $Q(A) = \int c\,
\mathrm{d}Q_\mathbf{X}$, and the supremum over sets $A$ of $(\mathbf{x}, b)$ reduces to one over functions
$c : \mathbf{x} \mapsto [0, 1]$, which is $\mathrm{TV}(P_\mathbf{X}, Q_\mathbf{X})$.
```

When the test sensitivity lies outside the calibration range, as at $s = 0.70$ and $s = 1.30$, the calibration and
test laws of $s_\mathrm{meas}$ barely overlap, $\mathrm{TV}$ is close to 1, and {eq}`eq-cal-tv` says almost nothing. Coverage then survives only through the
structure of the model.

```{prf:proposition} Pivotal scores are immune to nuisance shift
:label: prop-cal-pivot

Suppose the conditional law of the score $R = r(\mathbf{X}, B)$ given $s$ does not depend on $s$. Then, for a fixed
$q$, $\mathbb{P}(R \le q)$ is the same under every distribution of $s$, including point masses outside the
calibration range.
```

```{prf:proof}
$\mathbb{P}(R \le q) = \int \mathbb{P}(R \le q \mid s)\, \mathrm{d}P_s(s)$, and the integrand is a constant.
```

The feature map of T2.1 divides every rate by $s_\mathrm{meas}$ ({prf:ref}`rem-inf-equivariance`), which makes the
score approximately pivotal in $s$; the blind model has no such structure. The T4.2 experiment
(`calibration/t4_2/DESIGN.md`, `calibration/t4_2/evaluate.py`) applies both to the five test sets without
recalibration.

```{list-table} Conformal 90 percent intervals under injected sensitivity offsets (results/T4.2.json)
:header-rows: 1
:name: tab-cal-t42

* - $s$
  - Coverage, with $s_\mathrm{meas}$
  - Coverage, without
  - Mean width, with (GWd/tHM)
  - Mean width, without (GWd/tHM)
* - 0.70
  - 0.8745
  - 0.1028
  - 6.005
  - 7.894
* - 0.85
  - 0.8947
  - 0.6127
  - 5.852
  - 8.297
* - 1.00
  - 0.8923
  - 0.9377
  - 5.718
  - 8.751
* - 1.15
  - 0.9169
  - 0.7489
  - 5.595
  - 9.255
* - 1.30
  - 0.8996
  - 0.3626
  - 5.483
  - 9.798
```

The model with $s_\mathrm{meas}$ keeps its coverage within $[0.87, 0.93]$ under $\pm 30$ percent offsets, beyond the
training interval $[0.85, 1.15]$, and its intervals are narrower everywhere. The blind model loses coverage in
both directions, down to 0.1028 at $s = 0.70$. A second shift in T4.2 changes the flow regime of the pebble bed
(2000 rows from simulation runs with $\mu = 0.6$, whereas training used only $\mu = 0.2$ and $0.4$): coverage is
0.9055 with $s_\mathrm{meas}$ and 0.858 without. The test NLL by sensitivity for the three posterior networks of {doc}`03_inference` is shown in
{numref}`fig-cal-nll-by-s`.

```{figure} ../_static/img/results_t2_nll_by_sensitivity.png
:name: fig-cal-nll-by-s
:width: 100%
:alt: Test negative log-likelihood by detector sensitivity for T2.1, T2.2 and the R3.1 hybrid

Test NLL by detector sensitivity for the T2.1 MLP on peak features, the T2.2 CNN on spectra and the R3.1 hybrid
(lower is better). Sources: `results/T2.1.json`, `results/T2.2.json`, `posterior/r3_1/results_R3_1.json`.
```

```{prf:remark} Calibrating in distribution does not repair shift
:label: rem-cal-no-repair

Conformal calibration fits one number, $q_\alpha$, on data from $P$. If the score law changes under $Q$, nothing in
{prf:ref}`alg-cal-split` responds. In T4.1, the sibling pebble model evaluated in a shifted flow regime ($\mu = 0.6$)
covers 60.7 percent at nominal 90 before calibration and 61.8 percent after (`results/T4.1.json`). Under covariate shift with a
known likelihood ratio $\mathrm{d}Q_\mathbf{X}/\mathrm{d}P_\mathbf{X}$, weighting the calibration scores by that ratio
restores the guarantee {cite:p}`cal:tibshirani2019`; the ratio is not available when the test support lies outside
the calibration support.
```

## Estimating coverage: binomial confidence intervals

Every coverage number above is an estimate from a finite test set. If the $m$ hit indicators
$H_j = \mathbf{1}\{B_j \in C(\mathbf{X}_j)\}$ were independent with common mean $p$, their sum $K$ would be
$\mathrm{Binomial}(m, p)$.

```{prf:definition} Clopper-Pearson interval
:label: def-cal-cp

For $K = k$ successes in $m$ trials and confidence level $1 - \beta$, the *Clopper-Pearson interval*
{cite:p}`cal:clopper1934` is $[L(k), U(k)]$ with

$$
L(k) = \mathrm{Beta}^{-1}\!\left( \tfrac{\beta}{2};\, k,\, m - k + 1 \right),
\qquad
U(k) = \mathrm{Beta}^{-1}\!\left( 1 - \tfrac{\beta}{2};\, k + 1,\, m - k \right),
$$ (eq-cal-cp)

with the conventions $L(0) = 0$ and $U(m) = 1$; $\mathrm{Beta}^{-1}(\cdot\,; a, b)$ is the quantile function of the
$\mathrm{Beta}(a, b)$ distribution.
```

```{prf:lemma} Binomial tails are Beta tails
:label: lem-cal-binbeta

For $0 \le k < m$ and $K \sim \mathrm{Binomial}(m, p)$, $\mathbb{P}_p(K \le k) = \mathbb{P}(W > p)$ with
$W \sim \mathrm{Beta}(k + 1, m - k)$. In particular $p \mapsto \mathbb{P}_p(K \le k)$ is continuous and strictly
decreasing on $[0, 1]$, and $\mathbb{P}_p(K \le k)$ is non-decreasing in $k$.
```

```{prf:proof}
Let $V_1, \dots, V_m$ be i.i.d. $\mathcal{U}(0, 1)$. Then $K' = \#\{i : V_i \le p\} \sim \mathrm{Binomial}(m, p)$,
and $K' \le k$ holds exactly when fewer than $k + 1$ of the $V_i$ lie in $[0, p]$, i.e. when the $(k+1)$-th order
statistic exceeds $p$. That order statistic is $\mathrm{Beta}(k + 1, m - k)$, as in the proof of
{prf:ref}`prop-cal-beta`. A Beta law has a positive continuous density on $(0, 1)$, which gives the continuity and
strict monotonicity in $p$; monotonicity in $k$ is immediate from the left-hand side.
```

```{prf:theorem} Clopper-Pearson coverage
:label: thm-cal-cp

For every $p \in [0, 1]$, $\mathbb{P}_p\big( L(K) \le p \le U(K) \big) \ge 1 - \beta$.
```

```{prf:proof}
Upper end. Write $G_k(p) = \mathbb{P}_p(K \le k)$. For $k < m$, {prf:ref}`lem-cal-binbeta` and {eq}`eq-cal-cp` give
$G_k(U(k)) = \mathbb{P}(W > U(k)) = \beta/2$, and strict decrease in $p$ gives
$p > U(k) \iff G_k(p) < \beta/2$. Since $U(m) = 1$, the event $\{p > U(K)\}$ requires $K < m$. Let
$J = \{k < m : G_k(p) < \beta/2\}$. If $J$ is empty the event is impossible. Otherwise, since $G_k(p)$ is
non-decreasing in $k$, $J = \{0, 1, \dots, k^\ast\}$ with $k^\ast = \max J$, and

$$
\mathbb{P}_p(p > U(K)) = \mathbb{P}_p(K \le k^\ast) = G_{k^\ast}(p) < \beta/2 .
$$

Lower end. $m - K \sim \mathrm{Binomial}(m, 1 - p)$, and the Beta symmetry $W \sim \mathrm{Beta}(a, b) \Rightarrow
1 - W \sim \mathrm{Beta}(b, a)$ gives $L(k) = 1 - U'(m - k)$, where $U'$ is the upper limit computed for the count
$m - k$. Applying the upper-end argument to $(m - K, 1 - p)$ gives $\mathbb{P}_p(p < L(K)) < \beta/2$. A union bound
over the two ends completes the proof.
```

The interval is conservative (its coverage exceeds $1 - \beta$ for most $p$) because $K$ is discrete. Its real
weakness here is the independence assumption. A test set of 2071 rows contains 1579 pebbles (`results/T4.2.json`,
`n_pebbles`), and passes of one pebble share their burnup history, so their hit indicators are positively correlated.
For a sum of positively correlated indicators the variance exceeds $m p (1 - p)$, and an interval derived from the
binomial model is too narrow.

```{prf:remark} How the repository reports coverage uncertainty
:label: rem-cal-repo-ci

The acceptance tests do not rely on a binomial interval. T2.1 and T4.2 report a 95 percent pebble-cluster bootstrap
interval, resampling whole pebbles (1000 resamples; `cover` in `posterior/t2_1_eval.py`, `stats` in
`calibration/t4_2/evaluate.py`), and T2.2 and R3.1 the same with 2000 resamples (`posterior/t2_2/evaluate3.py`). The
acceptance criteria themselves are bands on the point estimate: $[0.87, 0.93]$ for T2.1 (`tests/test_T2_1.py`), and
1 percentage point on the mean over 200 cluster splits for T4.1 (`tests/test_T4_1.py`). The Clopper-Pearson interval
appears in `posterior/r3_3/completion_F6.py` as a secondary interval, labelled there as treating pebble-passes as
independent. On the pooled multi-pass test set (7710 pebble-passes, 6963 covered, coverage 0.9031) the cluster
bootstrap gives $[0.8960, 0.9098]$ and Clopper-Pearson $[0.8963, 0.9096]$ (`posterior/r3_3/completion_F6.json`):
the binomial interval is the narrower, as the argument above predicts.
```

For scale: at $p = 0.9$ and $m = 2071$ the binomial standard deviation of the estimated coverage is
$\sqrt{0.9 \cdot 0.1 / 2071} = 0.0066$, so the T2.1 band $[0.87, 0.93]$ is about $\pm 4.5$ binomial standard
deviations wide, a margin that leaves room for clustering, for the calibration-draw spread of
{prf:ref}`prop-cal-beta` and for a modest shift.

## In the code

```{list-table}
:header-rows: 1
:widths: 40 60

* - Concept
  - Implementation
* - Normalised score {eq}`eq-cal-score`, one row per pebble, $k = \lceil (n+1)(1-\alpha) \rceil$
  - `posterior/t2_1_train_v2.py` (end of `main`); `posterior/t2_1_fit_v2.json`
* - Cluster-weighted conformal quantile
  - `posterior/t2_2/evaluate3.py`; `posterior/r3_1/evaluate.py`
* - Coverage with pebble-cluster bootstrap
  - `posterior/t2_1_eval.py` (`cover`), `posterior/t2_1_eval_v2.py`; `results/T2.1.json`
* - Repeated cluster splits, reliability diagrams, CRPS, interval score {eq}`eq-cal-is`
  - `calibration/run_T4_1.py` (`qfin`, `clustered_splits`, `crps_gauss`, `interval_score`);
    `calibration/calibration_report.md`; `results/T4.1.json`
* - Sensitivity and flow-regime shift
  - `calibration/t4_2/DESIGN.md`, `calibration/t4_2/train_nosens.py`, `calibration/t4_2/evaluate.py`;
    `results/T4.2.json`
* - Clopper-Pearson {eq}`eq-cal-cp`
  - `posterior/r3_3/completion_F6.py` (`cp`); `posterior/r3_3/completion_F6.json`
* - Acceptance tests
  - `tests/test_T2_1.py`, `tests/test_T4_1.py`, `tests/test_T4_2.py`
```

## Exercises

1. Show that if $R_1, \dots, R_{n+1}$ are exchangeable and almost surely distinct, the rank of $R_{n+1}$ among them is
   uniform on $\{1, \dots, n+1\}$. Deduce {prf:ref}`thm-cal-coverage` from this fact directly.
2. With $n = 1050$ and $\alpha = 0.1$, compute the upper bound {eq}`eq-cal-upper` and compare it with the
   finite-sample level 0.9009 recorded in `results/T2.2.json`. Explain the small difference between
   $(n+1)(1-\alpha)/n$ and $(1-\alpha)(1 + 1/n)$.
3. For $\alpha = 0.01$ and $n = 50$, what does {prf:ref}`alg-cal-split` return? What is the smallest $n$ for which
   the interval is finite?
4. Prove that the Mondrian construction (separate calibration per group) has group-conditional coverage, and show by
   example that pooled calibration can have marginal coverage $1 - \alpha$ while one group covers less than
   $1 - 2\alpha$.
5. Compute the Clopper-Pearson 95 percent interval for the T2.1 conformal coverage at $s = 1.00$ (coverage 0.8923
   on 2071 rows, `results/T2.1.json`) and compare it with the recorded pebble-cluster bootstrap interval
   $[0.8785, 0.9061]$.
6. Suppose rows come in clusters of equal size $c$ with within-cluster correlation $\rho$ between hit indicators.
   Show that the variance of the estimated coverage is $\frac{p(1-p)}{m}\,(1 + (c - 1)\rho)$.
7. In {numref}`tab-cal-t42`, the blind model over-covers at $s = 1.00$ and under-covers at $s = 0.85$ and $1.15$.
   Using {prf:ref}`prop-inf-marginal`, explain both effects with a model in which the blind network's mean is
   approximately correct at $s = 1$ and its variance includes the spread of $s$ over the calibration mixture.

