# Multi-pass sequential update

A pebble in a pebble-bed core is not measured once. It leaves the core, passes the gamma station, is reloaded if its
burnup is below the discharge limit, and comes back some weeks later with more burnup. Chapter 3 produced, for every
single pass, an amortised posterior for the burnup at that pass. This chapter asks how much is gained by combining
the passes of one pebble, and why the answer in this repository is "very little".

Two facts decide it. First, a pebble gains burnup between passes, and the gain is uncertain: the prior on the
increment is much wider than a single measurement, so an old measurement says little about today's burnup. Second,
measurement errors of the same pebble are positively correlated across passes, because the same detector sensitivity
error and the same check-source reading enter every pass. We treat the two effects separately, prove a bound for
each, and then put them together with the numbers recorded for T3.1 and R3.3.

Notation in this chapter: $k = 1, 2, \dots$ is the pass index (written $p$ in {doc}`notation`), $B_k$ the burnup
after pass $k$, $\Delta_k$ the burnup gained in the core between passes $k-1$ and $k$, $\mu_k$ the measurement at
pass $k$ and $\sigma_k$ its standard deviation, and $\rho$ the between-pass correlation of measurement errors.

## The state-space model

```{prf:definition} Random-walk burnup model
:label: def-mp-model

Let $B_0 = 0$. For passes $k = 1, \dots, n$ the burnup and the measurement satisfy

$$
B_k = B_{k-1} + \Delta_k, \qquad \Delta_k \sim \mathcal{N}(m_k, v_k),
$$ (eq-mp-state)

$$
\mu_k = B_k + e_k, \qquad e_k \sim \mathcal{N}(0, \sigma_k^2),
$$ (eq-mp-obs)

with $\Delta_1, \dots, \Delta_n$ independent and independent of the errors $e_1, \dots, e_n$. In the *independent
error model* the $e_k$ are also mutually independent. The means $m_k$ and variances $v_k > 0$ form the *increment
prior*.
```

Equation {eq}`eq-mp-state` is the state (or process) equation and {eq}`eq-mp-obs` the observation equation of a
scalar linear Gaussian state-space model. The state is a Gaussian random walk with drift; by induction,

$$
B_k \sim \mathcal{N}\big(c_k, C_k\big), \qquad c_k = \sum_{j \le k} m_j, \quad C_k = \sum_{j \le k} v_j, \qquad
\operatorname{Cov}(B_i, B_j) = C_{\min(i, j)}.
$$ (eq-mp-prior-cov)

The covariance follows from writing $B_j = B_i + \sum_{i < l \le j} \Delta_l$ for $i \le j$ and using independence of
the increments.

```{prf:remark} What the measurement is in the code
:label: rem-mp-depriored

The T2.1 network returns a posterior $\mathcal{N}(\hat{B}_k, \hat{\sigma}_k^2)$ for one pass, and that posterior already
contains the label distribution of the training set at pass $k$, approximated by $\mathcal{N}(a_k, w_k^2)$. Using it
unchanged as a measurement would count that prior once per pass. The design (`posterior/t3_1/DESIGN.md`) therefore
divides it out:

$$
\frac{1}{\sigma_k^2} = \frac{1}{\hat{\sigma}_k^2} - \frac{1}{w_k^2}, \qquad
\mu_k = \sigma_k^2 \left( \frac{\hat{B}_k}{\hat{\sigma}_k^2} - \frac{a_k}{w_k^2} \right).
$$ (eq-mp-depriored)

The pair $(\mu_k, \sigma_k^2)$ is the Gaussian likelihood of the pass; it is the measurement of
{eq}`eq-mp-obs`. Because $w_k$ is tens of GWd/tHM and $\hat{\sigma}_k$ about 2, the correction is small: `results/T3.1.json`
records a mean of $\sigma_k^2 / \hat{\sigma}_k^2 = 1.0204$ and no row needing the fallback to the raw $(\hat{B}_k, \hat{\sigma}_k)$.
```

The division in {eq}`eq-mp-depriored` and the update below both rest on one identity.

```{prf:lemma} Product of Gaussian densities
:label: lem-mp-product

For $A, D > 0$ and real $a, d$,

$$
\mathcal{N}(x; a, A)\, \mathcal{N}(x; d, D) \propto \mathcal{N}(x; c, C), \qquad
\frac{1}{C} = \frac{1}{A} + \frac{1}{D}, \qquad c = C \left( \frac{a}{A} + \frac{d}{D} \right),
$$ (eq-mp-product)

where the proportionality constant does not depend on $x$.
```

```{prf:proof}
The logarithm of the left side is, up to terms free of $x$,
$-\tfrac{1}{2}\big[x^2 (A^{-1} + D^{-1}) - 2x (a A^{-1} + d D^{-1})\big]
= -\tfrac{1}{2} C^{-1} (x^2 - 2 x c) = -\tfrac{1}{2} C^{-1} (x - c)^2 + \text{const}$,
which is the logarithm of $\mathcal{N}(x; c, C)$ up to a constant.
```

Reading {eq}`eq-mp-product` backwards gives {eq}`eq-mp-depriored`: the T2.1 posterior is the product of the
training prior and the likelihood, so the likelihood precision is the posterior precision minus the prior precision.

## Conjugate update and the Kalman recursion

Let $\mathcal{F}_k = \sigma(\mu_1, \dots, \mu_k)$ denote the information after $k$ passes. We want the filtering
distribution $p(B_k \mid \mu_{1:k})$.

```{prf:theorem} Gaussian filtering recursion
:label: thm-mp-kalman

Under the independent error model of {prf:ref}`def-mp-model`, $B_k \mid \mu_{1:k} \sim \mathcal{N}(M_k, P_k)$, where
$M_0 = 0$, $P_0 = 0$ and, for $k \ge 1$,

$$
M_k^- = M_{k-1} + m_k, \qquad P_k^- = P_{k-1} + v_k,
$$ (eq-mp-predict)

$$
K_k = \frac{P_k^-}{P_k^- + \sigma_k^2}, \qquad
M_k = M_k^- + K_k\,(\mu_k - M_k^-), \qquad P_k = (1 - K_k)\, P_k^- = \frac{P_k^- \sigma_k^2}{P_k^- + \sigma_k^2}.
$$ (eq-mp-kalman)
```

```{prf:proof}
Induction on $k$. For $k = 0$ the claim is $B_0 = 0$, a degenerate Gaussian. Suppose
$B_{k-1} \mid \mu_{1:k-1} \sim \mathcal{N}(M_{k-1}, P_{k-1})$.

*Predict.* $\Delta_k$ is independent of $(B_{k-1}, \mu_{1:k-1})$, so conditionally on $\mu_{1:k-1}$ the sum
$B_k = B_{k-1} + \Delta_k$ is Gaussian with mean $M_{k-1} + m_k$ and variance $P_{k-1} + v_k$, which is
{eq}`eq-mp-predict`.

*Update.* By Bayes' rule, $p(B_k \mid \mu_{1:k}) \propto p(\mu_k \mid B_k, \mu_{1:k-1})\, p(B_k \mid \mu_{1:k-1})$.
Given $B_k$, $\mu_k = B_k + e_k$ depends on the past only through $B_k$, since $e_k$ is independent of
$(e_1, \dots, e_{k-1}, \Delta_1, \dots, \Delta_k)$. Hence the first factor is $\mathcal{N}(\mu_k; B_k, \sigma_k^2)$,
which as a function of $B_k$ is $\mathcal{N}(B_k; \mu_k, \sigma_k^2)$. {prf:ref}`lem-mp-product` with
$(a, A) = (M_k^-, P_k^-)$ and $(d, D) = (\mu_k, \sigma_k^2)$ gives a Gaussian with precision
$1/P_k = 1/P_k^- + 1/\sigma_k^2$ and mean $M_k = P_k(M_k^-/P_k^- + \mu_k/\sigma_k^2)$. Writing
$P_k / \sigma_k^2 = K_k$ and $P_k / P_k^- = 1 - K_k$ turns the mean into $M_k^- + K_k(\mu_k - M_k^-)$.
```

This is the scalar case of the filter of {cite:t}`mp:kalman1960`. The recursion is exact because every distribution
involved is Gaussian; the gain $K_k \in (0, 1)$ is the weight the new pass receives against the prediction.

```{prf:algorithm} Sequential update of one pebble (T3.1)
:label: alg-mp-kalman

**Inputs** increment prior $(m_k, v_k)_{k=1}^{6}$; for the passes of one pebble with an estimate, pass index $k$ and
measurement $(\mu_k, \sigma_k^2)$ from {eq}`eq-mp-depriored`

**Output** filtering mean and variance $(M_k, P_k)$ at every pass with an estimate

1. $M \leftarrow 0$, $P \leftarrow 0$, $k_0 \leftarrow 0$
2. For each pass $k$ with an estimate, in increasing order:
    1. For $j = k_0 + 1, \dots, k$: $M \leftarrow M + m_j$, $P \leftarrow P + v_j$ (predict through gaps)
    2. $P' \leftarrow (1/P + 1/\sigma_k^2)^{-1}$, $M \leftarrow P'(M/P + \mu_k/\sigma_k^2)$, $P \leftarrow P'$
    3. Record $(M_k, P_k) = (M, P)$; $k_0 \leftarrow k$
3. Interval at pass $k$: $M_k \pm q \sqrt{P_k}$ with the T2.1 conformal factor $q$
```

A pass without an estimate (true burnup outside $[1, 200]$ GWd/tHM) gets only predict steps, step 2.1. No smoothing
is done: the estimate at pass $k$ never uses later passes.

## How much the update can narrow the interval

```{prf:theorem} Variance of the update
:label: thm-mp-variance

In {prf:ref}`thm-mp-kalman`, for every $k \ge 1$:

1. $P_k \le \min(P_k^-, \sigma_k^2)$, with strict inequality in both when $P_k^-$ and $\sigma_k^2$ are positive and
   finite;
2. $P_k \ge \dfrac{v_k\, \sigma_k^2}{v_k + \sigma_k^2}$, whatever the earlier passes were;
3. consequently the ratio of the sequential to the single-pass standard deviation obeys

$$
\sqrt{\frac{v_k}{v_k + \sigma_k^2}} \;\le\; \frac{\sqrt{P_k}}{\sigma_k} \;\le\; 1.
$$ (eq-mp-ratio-bound)
```

```{prf:proof}
(1) From {eq}`eq-mp-kalman`, $1/P_k = 1/P_k^- + 1/\sigma_k^2$ exceeds each of $1/P_k^-$ and $1/\sigma_k^2$, strictly
when both are finite and positive.

(2) The map $x \mapsto x \sigma_k^2/(x + \sigma_k^2)$ is increasing on $[0, \infty)$, since its derivative is
$\sigma_k^4/(x + \sigma_k^2)^2 > 0$. Because $P_{k-1} \ge 0$, {eq}`eq-mp-predict` gives $P_k^- \ge v_k$, and
evaluating the increasing map at $v_k$ gives the bound.

(3) Divide (1) and (2) by $\sigma_k^2$ and take square roots.
```

The lower bound in (2) is attained when $P_{k-1} = 0$, that is when the burnup at the previous pass is known
exactly. Even then, the prediction of $B_k$ carries the full increment variance $v_k$, so the best the history can
contribute is one extra Gaussian observation of variance $v_k$. When a single pass is much sharper than the
increment prior, $\sigma_k^2 \ll v_k$, a first-order expansion of {eq}`eq-mp-ratio-bound` gives

$$
1 - \frac{\sqrt{P_k}}{\sigma_k} \;\le\; 1 - \sqrt{\frac{v_k}{v_k + \sigma_k^2}} \;\approx\; \frac{\sigma_k^2}{2 v_k},
$$ (eq-mp-gain-small)

so the relative width reduction is at most about half the variance ratio.

```{prf:example} The size of the gain in T3.1
:label: ex-mp-t31-gain

`results/T3.1.json` records the increment prior from 4504 training pebbles: variances $v_k$ of 84.30, 89.60, 88.52,
90.76, 87.56 and 70.43 (GWd/tHM)$^2$ for passes 1 to 6, and mean single-pass standard deviations $\hat{\sigma}_k$ of 2.162,
1.685, 1.473, 1.561, 2.032 and 3.304 GWd/tHM. With $\sigma_k^2 \approx 1.0204\, \hat{\sigma}_k^2$
({prf:ref}`rem-mp-depriored`), the lower bound of {eq}`eq-mp-ratio-bound` evaluated at these pass means (computed
here, not a recorded result) is about 0.984, 0.988, 0.987 and 0.977 at passes 2 to 5 and 0.929 at pass 6. The
recorded width ratios of sequential to independent intervals are 0.9924, 0.9916, 0.9892, 0.9776 and 0.9474 at passes
2 to 6, and 0.9889 pooled. These are measured against the T2.1 interval, whose standard deviation
$\hat{\sigma}_k$ is slightly smaller than $\sigma_k$, and are ratios of mean widths over heterogeneous pebbles, so
the comparison with a bound at the pass means is approximate. The update is working as the theory says it must: it can only shave a percent or a few
percent off the width, and the largest gain is at pass 6, where the single pass is worst and the increment prior
narrowest.
```

## Correlated measurement errors

The proof of {prf:ref}`thm-mp-kalman` used the independence of $e_k$ from the earlier errors. In the station this
fails. Every pass of a pebble in the T3.1 simulation shares one true sensitivity $s \sim \mathcal{U}[0.85, 1.15]$
and one check-source reading $s_\mathrm{meas}$ (`posterior/t3_1/DESIGN.md`), so a pebble whose sensitivity is
misjudged is misjudged the same way at every pass. The simplest model of this is the equicorrelated one.

```{prf:definition} Equicorrelated errors
:label: def-mp-equi

The errors $\mathbf{e} = (e_1, \dots, e_n)$ are *equicorrelated* with correlation $\rho$ if they are jointly Gaussian
with mean zero, $\operatorname{Var}(e_k) = \sigma_k^2$ and $\operatorname{Corr}(e_j, e_k) = \rho$ for $j \ne k$.
With equal variances $\sigma_k = \sigma$ the covariance matrix is

$$
\boldsymbol{\Sigma} = \sigma^2 \big[ (1 - \rho) \mathbf{I} + \rho\, \mathbf{1}\mathbf{1}^{\top} \big],
$$ (eq-mp-equi)

where $\mathbf{1}$ is the vector of ones.
```

```{prf:lemma} Spectrum of the equicorrelated matrix
:label: lem-mp-spectrum

The matrix {eq}`eq-mp-equi` has eigenvalue $\sigma^2(1 + (n - 1)\rho)$ with eigenvector $\mathbf{1}$ and eigenvalue
$\sigma^2(1 - \rho)$ with multiplicity $n - 1$ on the orthogonal complement of $\mathbf{1}$. It is positive definite
if and only if $-1/(n - 1) < \rho < 1$.
```

```{prf:proof}
$\boldsymbol{\Sigma}\mathbf{1} = \sigma^2[(1 - \rho) + \rho n]\mathbf{1}$, and for $\mathbf{u} \perp \mathbf{1}$,
$\boldsymbol{\Sigma}\mathbf{u} = \sigma^2(1 - \rho)\mathbf{u}$. Positive definiteness is positivity of both
eigenvalues.
```

For $\rho \ge 0$ the model has a physical reading that also explains where the correlation comes from.

```{prf:lemma} Shared random effect
:label: lem-mp-random-effect

Let $\rho \in [0, 1)$, let $u, \varepsilon_1, \dots, \varepsilon_n$ be independent standard normal variables, and set

$$
e_k = \sigma_k \big( \sqrt{\rho}\, u + \sqrt{1 - \rho}\, \varepsilon_k \big).
$$ (eq-mp-random-effect)

Then $\mathbf{e}$ is equicorrelated with correlation $\rho$ and variances $\sigma_k^2$, and
$\operatorname{Cov}(e_j, e_k) = \rho\, \sigma_j \sigma_k$ for $j \ne k$.
```

```{prf:proof}
$\operatorname{Var}(e_k) = \sigma_k^2(\rho + 1 - \rho) = \sigma_k^2$, and for $j \ne k$ only the shared term
contributes: $\operatorname{Cov}(e_j, e_k) = \sigma_j \sigma_k \rho \operatorname{Var}(u) = \rho \sigma_j \sigma_k$.
```

The variable $u$ is a per-pebble bias common to all passes (here, mostly the sensitivity and check-source error),
and $\varepsilon_k$ is the fresh noise of each pass (counting statistics, cooling time). The covariance
$\rho \sigma_j \sigma_k$ is exactly the matrix built in `posterior/r3_3/common.py`.

### The mean of equicorrelated measurements

Consider first the static problem: a fixed quantity $\theta$ measured $n$ times, $\mathbf{X} = \theta \mathbf{1} +
\mathbf{e}$, with $\mathbf{e}$ equicorrelated with common variance $\sigma^2$. A linear estimator
$\hat{\theta} = \mathbf{a}^\top \mathbf{X}$ is unbiased for every $\theta$ if and only if $\mathbf{a}^\top \mathbf{1} = 1$.
The best such estimator is the generalised least squares (GLS) estimator of {cite:t}`mp:aitken1936`,
$\hat{\theta}_\mathrm{GLS} = (\mathbf{1}^\top \boldsymbol{\Sigma}^{-1} \mathbf{1})^{-1} \mathbf{1}^\top
\boldsymbol{\Sigma}^{-1} \mathbf{X}$. For this covariance the result can be proved directly.

```{prf:theorem} Variance of the best linear unbiased estimator under equicorrelation
:label: thm-mp-blue

Let $0 \le \rho < 1$. Among all linear unbiased estimators of $\theta$, the sample mean $\bar{X}$ has the smallest
variance; it coincides with $\hat{\theta}_\mathrm{GLS}$, and

$$
\operatorname{Var}(\bar{X}) = \frac{\sigma^2 \big(1 + (n - 1)\rho\big)}{n}
= \sigma^2 \rho + \frac{\sigma^2 (1 - \rho)}{n}.
$$ (eq-mp-blue-var)

In particular $\operatorname{Var}(\bar{X})$ decreases in $n$ and

$$
\lim_{n \to \infty} \operatorname{Var}(\bar{X}) = \sigma^2 \rho .
$$ (eq-mp-blue-limit)
```

```{prf:proof}
For $\mathbf{a}$ with $\mathbf{a}^\top \mathbf{1} = 1$,

$$
\operatorname{Var}(\mathbf{a}^\top \mathbf{X}) = \mathbf{a}^\top \boldsymbol{\Sigma} \mathbf{a}
= \sigma^2 \big[ (1 - \rho) \lVert \mathbf{a} \rVert^2 + \rho\, (\mathbf{a}^\top \mathbf{1})^2 \big]
= \sigma^2 \big[ (1 - \rho) \lVert \mathbf{a} \rVert^2 + \rho \big].
$$

By the Cauchy-Schwarz inequality, $1 = (\mathbf{a}^\top \mathbf{1})^2 \le \lVert \mathbf{a} \rVert^2 n$, so
$\lVert \mathbf{a} \rVert^2 \ge 1/n$ with equality if and only if $\mathbf{a} = \mathbf{1}/n$. Since $1 - \rho > 0$,
the variance is minimised exactly by $\mathbf{a} = \mathbf{1}/n$, with value $\sigma^2[(1 - \rho)/n + \rho]$, which is
{eq}`eq-mp-blue-var`. The GLS estimator is the minimum-variance linear unbiased estimator (Gauss-Markov-Aitken), so
it equals $\bar{X}$; directly, $\boldsymbol{\Sigma}^{-1}\mathbf{1} = \mathbf{1}/(\sigma^2(1 + (n-1)\rho))$ by
{prf:ref}`lem-mp-spectrum`, and the GLS weights are $\mathbf{1}/n$. The limit is immediate from the second form of
{eq}`eq-mp-blue-var`.
```

The random-effect form gives the same result in one line: $\bar{X} - \theta = \sigma\sqrt{\rho}\, u +
\sigma\sqrt{1 - \rho}\, \bar{\varepsilon}$, and averaging removes the fresh noise $\bar{\varepsilon}$ but never the
shared bias $u$.

```{prf:corollary} Effective number of passes and overconfidence
:label: cor-mp-neff

Under {prf:ref}`thm-mp-blue`, $n$ equicorrelated measurements carry the information of

$$
n_\mathrm{eff} = \frac{n}{1 + (n - 1)\rho} \;<\; \frac{1}{\rho}
$$ (eq-mp-neff)

independent ones. A procedure that treats them as independent reports the variance $\sigma^2 / n$ and
underestimates the true variance by the factor $1 + (n - 1)\rho$; its nominal standard deviation must be inflated by
$\sqrt{1 + (n - 1)\rho}$.
```

```{prf:proof}
$n_\mathrm{eff}$ solves $\sigma^2 / n_\mathrm{eff} = \operatorname{Var}(\bar{X})$. It increases in $n$ towards
$1/\rho$. The factor is the ratio of {eq}`eq-mp-blue-var` to $\sigma^2/n$.
```

With $\rho = 0.194$, no number of passes is worth more than $1/\rho \approx 5.2$ independent ones, and six passes are
worth about 3.05. These are the $n_\mathrm{eff}$ values tabulated in `posterior/r3_3/DIAGNOSIS.md`, which also lists
the coverage implied at the conformal factor $q$: a nominally 90 percent interval with standard deviation too small
by $\sqrt{1 + (n-1)\rho}$ covers with probability $2\Phi\big(q/\sqrt{1 + (n-1)\rho}\big) - 1$, which is 0.7405 at
pass 6 on the cal split.

### Correlation inside the random-walk filter

The static bound overstates the problem for the filter, because in the random walk the earlier passes carry little
weight anyway ({prf:ref}`thm-mp-variance`). The two effects combine as follows in the smallest case.

```{prf:proposition} Two passes with correlated errors
:label: prop-mp-two-pass

Take two passes with a flat prior on $B_1$, measurement variance $\sigma^2$ at both, increment variance $v$ and
$\operatorname{Corr}(e_1, e_2) = \rho \in [0, 1]$. The best linear unbiased estimator of $B_2$ from
$(\mu_1, \mu_2)$ has variance $P_2$ with

$$
\frac{P_2}{\sigma^2} = \frac{v + \sigma^2 (1 - \rho^2)}{v + 2\sigma^2 (1 - \rho)}
\;=\; 1 - \frac{\sigma^2}{v}(1 - \rho)^2 + O\!\left(\frac{\sigma^4}{v^2}\right).
$$ (eq-mp-two-pass)
```

```{prf:proof}
Two unbiased estimators of $B_2$ are available: $T_1 = \mu_2$ with error $e_2$, variance $a = \sigma^2$, and
$T_2 = \mu_1 + m_2$ with error $e_1 - (\Delta_2 - m_2)$, variance $b = \sigma^2 + v$. Their errors have covariance
$c = \operatorname{Cov}(e_2, e_1) = \rho\sigma^2$, because $\Delta_2$ is independent of both errors. The variance of
$wT_1 + (1 - w)T_2$ is $w^2 a + (1-w)^2 b + 2w(1-w)c$, a convex quadratic in $w$ with minimum
$(ab - c^2)/(a + b - 2c)$. Substituting,
$P_2 = \sigma^2(\sigma^2 + v - \rho^2\sigma^2)/(v + 2\sigma^2 - 2\rho\sigma^2)$. For the expansion write
$r = \sigma^2/v$; the ratio is $(1 + r(1 - \rho^2))/(1 + 2r(1 - \rho)) = 1 + r(1 - \rho^2) - 2r(1 - \rho) + O(r^2)
= 1 - r(1 - \rho)^2 + O(r^2)$.
```

Both mechanisms of this chapter are visible in {eq}`eq-mp-two-pass`: the gain is proportional to the variance ratio
$\sigma^2/v$, and correlation multiplies it by $(1 - \rho)^2$. At $\rho = 1$ there is no gain at all, since
$\mu_2 - \mu_1 = \Delta_2$ exactly and the first pass adds nothing about $e_2$. At pass-2 values from
`results/T3.1.json` ($\sigma^2 \approx 2.90$, $v = 89.60$), the standard-deviation ratio $\sqrt{P_2}/\sigma$ is 0.985
for $\rho = 0$ and 0.990 for $\rho = 0.194$ (computed here). Correlation removes about a third of an already small
gain.

```{prf:remark} Exact conditioning for general passes
:label: rem-mp-exact

For $k$ passes with unequal $\sigma_j$, the vector $(B_k, \mu_1, \dots, \mu_k)$ is jointly Gaussian with
$\mathbb{E}\mu_j = c_j$, $\operatorname{Cov}(\mu_i, \mu_j) = C_{\min(i,j)} + E_{ij}$ and
$\operatorname{Cov}(B_k, \mu_j) = C_{\min(j,k)}$, where $E_{jj} = \sigma_j^2$ and $E_{ij} = \rho\sigma_i\sigma_j$
from {eq}`eq-mp-prior-cov` and {prf:ref}`lem-mp-random-effect`. Gaussian conditioning gives

$$
\mathbb{E}[B_k \mid \mu_{1:k}] = c_k + \mathbf{g}^\top \mathbf{S}^{-1}(\boldsymbol{\mu} - \mathbf{c}), \qquad
\operatorname{Var}(B_k \mid \mu_{1:k}) = C_k - \mathbf{g}^\top \mathbf{S}^{-1}\mathbf{g},
$$ (eq-mp-exact)

with $\mathbf{S}_{ij} = C_{\min(i,j)} + E_{ij}$ and $\mathbf{g}_j = C_{\min(j,k)}$. With at most six passes this
$k \times k$ solve is cheap, and it is what the refit does. An equivalent recursive form augments the state to
$(B_k, u)$ with $u$ the shared effect of {eq}`eq-mp-random-effect`, which restores independent observation noise
and lets {prf:ref}`alg-mp-kalman` run on a two-dimensional state. At $\rho = 0$, {eq}`eq-mp-exact` reproduces
{eq}`eq-mp-kalman`.
```

## Estimating the correlation

```{prf:definition} Moment estimator of the between-pass correlation
:label: def-mp-rho-hat

Let $z_{ia} = (B_{ia} - \hat{B}_{ia})/\hat{\sigma}_{ia}$ be the standardised residual of pebble $i$ at pass $a$, where
$B_{ia}$ is the true burnup (the label `y` in the code) and $(\hat{B}_{ia}, \hat{\sigma}_{ia})$ the T2.1 output. With
$n_i$ passes of pebble $i$,

$$
\hat{\rho} = \frac{\sum_i \sum_{a \ne b} z_{ia} z_{ib} \,\big/ \sum_i n_i(n_i - 1)}
{\sum_i \sum_a z_{ia}^2 \,\big/ \sum_i n_i}.
$$ (eq-mp-rho-hat)
```

The numerator averages the products over ordered pairs of distinct passes of the same pebble, the denominator is the
mean square, so $\hat{\rho}$ estimates $\operatorname{Corr}(z_a, z_b)$ for residuals with mean near zero. Confidence
intervals resample whole pebbles (a cluster bootstrap), because passes of one pebble are dependent.

## What the repository found

T3.1 ran {prf:ref}`alg-mp-kalman` on 1579 held-out test pebbles (7710 pebble-passes) with the T2.1 conformal factor
$q = 1.5826$, and required 90 percent coverage in $[0.87, 0.93]$ pooled and at every pass, together with a pooled
width-ratio upper confidence bound below 1. The width condition held, but coverage at passes 1 (0.9304) and 6
(0.8654) was outside the band, and `results/T3.1.json` records `passed: false`. The design had already named the
reason to expect trouble: shared $s$ and $s_\mathrm{meas}$ make the per-pass errors positively correlated.

R3.3 then estimated $\rho$ with {eq}`eq-mp-rho-hat` before any refit (`posterior/r3_3/DIAGNOSIS.md`): 0.1940 with
95 percent CI $[0.1666, 0.2213]$ on the cal split (1050 pebbles) and 0.1921, $[0.1671, 0.2175]$ on test. The cal CI
excludes zero, so the refit with {eq}`eq-mp-exact` and the cal value $\rho = 0.1940$ was run once on test, with $q$
unchanged. The results are in `posterior/r3_3/results_R3_3.json`, with bootstrap and Clopper-Pearson intervals in
`posterior/r3_3/completion_F6.json`.

```{list-table} T3.1 and its R3.3 refit: coverage of 90 percent intervals and width ratio to the independent interval. Sources: results/T3.1.json, posterior/r3_3/results_R3_3.json, posterior/r3_3/completion_F6.json.
:header-rows: 1
:name: tab-mp-t31

* - group
  - $n$
  - coverage, independent
  - coverage, T3.1 sequential
  - coverage, refit [95% bootstrap CI]
  - width ratio, T3.1
  - width ratio, refit
* - pooled
  - 7710
  - 0.9043
  - 0.9013
  - 0.9031 [0.8960, 0.9098]
  - 0.9889
  - 0.9928
* - pass 1
  - 1552
  - 0.9304
  - 0.9304
  - 0.9304 [0.9176, 0.9428]
  - 1.0008
  - 1.0008
* - pass 2
  - 1579
  - 0.9132
  - 0.9082
  - 0.9145 [0.9006, 0.9278]
  - 0.9924
  - 0.9976
* - pass 3
  - 1579
  - 0.8911
  - 0.8904
  - 0.8873 [0.8721, 0.9012]
  - 0.9916
  - 0.9952
* - pass 4
  - 1579
  - 0.8790
  - 0.8740
  - 0.8765 [0.8594, 0.8923]
  - 0.9892
  - 0.9924
* - pass 5
  - 1213
  - 0.9151
  - 0.9110
  - 0.9118 [0.8957, 0.9268]
  - 0.9776
  - 0.9832
* - pass 6
  - 208
  - 0.8702
  - 0.8654
  - 0.8846 [0.8413, 0.9245]
  - 0.9474
  - 0.9622
```

```{figure} ../_static/img/results_t3_1_coverage_per_pass.png
:name: fig-mp-coverage
:width: 100%
:alt: T3.1 coverage per pass for the sequential update after the R3.3 refit and for independent per-pass intervals

Coverage of 90 percent intervals per pass and pooled, for the sequential update after the equicorrelated refit and for
independent per-pass intervals, with 95 percent pebble-bootstrap intervals; the shaded band is $[0.87, 0.93]$.
Sources: `posterior/r3_3/completion_F6.json`, `posterior/r3_3/results_R3_3.json`.
```

The theory of this chapter accounts for each feature of {numref}`tab-mp-t31`.

- *The gain is small.* {prf:ref}`thm-mp-variance` caps it by $\sigma_k^2/(2v_k)$ to first order, a percent or two
  for passes 2 to 5; {prf:ref}`ex-mp-t31-gain` compares the bound with the recorded ratios.
- *Correlation shrinks it further.* {prf:ref}`prop-mp-two-pass` predicts the factor $(1-\rho)^2 \approx 0.65$ on the
  variance gain. The refit ratios move towards 1 accordingly: pooled from 0.9889 to 0.9928, pass 6 from 0.9474 to
  0.9622.
- *The naive overconfidence bound does not apply.* {prf:ref}`cor-mp-neff` treats every pass as equally informative
  about one fixed quantity, and implies coverage 0.7405 at pass 6. The filter instead puts nearly all weight on the
  current pass, so ignoring $\rho$ costs little coverage; the observed pass-6 coverage was 0.8654 before the refit and
  0.8846 after it. `posterior/r3_3/REPORT.md` reads the result the same way.
- *Pass 1 is outside the reach of any multi-pass model.* At pass 1 there is no history, and the sequential interval
  equals the independent one up to the prior of {eq}`eq-mp-predict`. Its coverage 0.9304 exceeds the band edge 0.93
  because the single-pass T2.1 standard deviations are conservative there: the standard deviation of $z$ at pass 1 is
  0.8759 on test (`posterior/r3_3/diagnosis.json`). After the refit only pass 1 fails, and the verdict recorded in
  `posterior/r3_3/results_R3_3.json` is "T3.1 failed".

The general lesson is quantitative. Repeated passes sharpen the estimate of a quantity that changes between passes
only when the change is predictable to within the single-pass error, $v_k \lesssim \sigma_k^2$; here $v_k$ is about 6 (pass 6) to
40 (pass 3) times $\sigma_k^2$ at the pass means of `results/T3.1.json`. And a shared error component sets a floor $\sigma^2\rho$ that no number of passes removes
({eq}`eq-mp-blue-limit`). The place to gain precision is the single pass, and the place to gain calibration is the
per-pass standard deviation.

## In the code

```{list-table}
:header-rows: 1
:widths: 40 60

* - Theory
  - Code
* - de-priored measurement {eq}`eq-mp-depriored`
  - `posterior/t3_1/seq.py`, `likelihood(mu, sd, a, w)`; returns $(\mu_k, \sigma_k^2)$ and the fallback mask
* - {prf:ref}`alg-mp-kalman` (independent errors)
  - `posterior/t3_1/seq.py`, `filt(key, pas, l, varl, m_inc, v_inc)`; `l`, `varl` are $\mu_k$, $\sigma_k^2$;
    `m_inc`, `v_inc` are $m_k$, $v_k$
* - increment prior $(m_k, v_k)$ and label prior $(a_k, w_k)$
  - `posterior/t3_1/run.py`, `prior_from_train()`; values in `results/T3.1.json` under `prior`
* - discharge decision at 160 GWd/tHM
  - `posterior/t3_1/seq.py`, `rates(y, lo, thr=160.0)`
* - estimator {eq}`eq-mp-rho-hat` and cluster bootstrap
  - `posterior/r3_3/common.py`, `stats`, `rho_est`, `rho_with_ci`; run by `posterior/r3_3/diagnosis.py`
* - exact conditioning {eq}`eq-mp-exact`
  - `posterior/r3_3/common.py`, `filt_equi(key, pas, l, varl, m_inc, v_inc, rho)`; `P` is $C_{\min(i,j)}$, `E` the
    equicorrelated error covariance, `c` the vector $\mathbf{g}$
* - refit and its evaluation
  - `posterior/r3_3/refit.py`, `posterior/r3_3/completion_F6.py`
* - Acceptance tests
  - `tests/test_T3_1.py`, `tests/test_R3_3.py`
```

The docstring of `filt_equi` states that $\rho = 0$ reproduces `seq.filt`, which is the last sentence of
{prf:ref}`rem-mp-exact`.

## Exercises

1. Derive {eq}`eq-mp-kalman` a second way, by writing $(B_k, \mu_k)$ given $\mu_{1:k-1}$ as a bivariate Gaussian and
   applying the conditional-mean formula $\mathbb{E}[X \mid Y] = \mathbb{E}X + \operatorname{Cov}(X, Y)
   \operatorname{Var}(Y)^{-1}(Y - \mathbb{E}Y)$.
2. Show that if all $\sigma_k = \sigma$ and $v_k = v$, the variances $P_k$ converge to the positive root of
   $P^2 + vP - v\sigma^2 = 0$. Evaluate it for $v = 88$ and $\sigma^2 = 3$ and compare with the bound of
   {prf:ref}`thm-mp-variance`.
3. Prove that the equicorrelated matrix {eq}`eq-mp-equi` with $\rho < 0$ cannot arise from the shared random effect
   {eq}`eq-mp-random-effect`, and find the smallest $\rho$ for which it is a covariance matrix when $n = 6$.
4. With unequal variances $\sigma_k^2$ and covariance $\rho\sigma_j\sigma_k$, find the GLS weights for the mean of
   $n$ measurements and show that its variance still tends to a positive limit as $n \to \infty$ when the
   $\sigma_k$ are bounded below.
5. Using {eq}`eq-mp-two-pass`, find the $\rho$ at which half of the uncorrelated gain is lost, to first order in
   $\sigma^2/v$.
6. Write out the two-dimensional state $(B_k, u)$ of {prf:ref}`rem-mp-exact`: give the transition matrix, the
   process noise covariance and the observation row, and check numerically against `filt_equi` on one pebble.
7. The estimator {eq}`eq-mp-rho-hat` divides by the mean square, not the variance. Show that if the residuals have
   mean $\delta \ne 0$, variance $\tau^2$ and true correlation $\rho$, the estimator tends to
   $(\rho\tau^2 + \delta^2)/(\tau^2 + \delta^2)$, and evaluate the bias with the recorded cal values mean $z = 0.0307$ and
   sd $z = 0.9396$ from `posterior/r3_3/diagnosis.json`.

