# Amortised simulation-based inference

Chapters 1 and 2 built a simulator: given a burnup $B$ and the nuisance variables of the station, it produces a
gamma spectrum $\mathbf{y}$. This chapter inverts it. We set up the inverse problem as a Bayesian one, replace the
intractable posterior by a network $q_\theta(B \mid \mathbf{x})$ trained once on simulated pairs, and prove that the
training objective used in the code, the expected negative log-likelihood, has the true posterior as its minimiser.
The chapter closes with an information argument that compares the two input representations used in the repository,
peak features and full spectra.

Notation in this chapter: $\theta$ denotes the weights of the inference network (written $\phi$ in
{doc}`notation`), and the nuisance variables of the forward model are collected in $\boldsymbol{\eta}$.

## The inverse problem

```{prf:definition} Statistical model of the station
:label: def-inf-model

Let $B \in \mathbb{R}_{>0}$ be the burnup of a pebble, $\boldsymbol{\eta} = (s, t_\mathrm{cool}, \dots)$ the nuisance
variables (detector sensitivity $s$, cooling time $t_\mathrm{cool}$, counting time and background), and
$\mathbf{y} \in \mathbb{N}_0^K$ the recorded spectrum. The *model* is the joint density

$$
\pi(B, \boldsymbol{\eta}, \mathbf{y}) = p(B)\, p(\boldsymbol{\eta})\, p(\mathbf{y} \mid B, \boldsymbol{\eta}),
$$ (eq-inf-joint)

where $p(B)$ is the prior over the burnup of pebbles arriving at the station, $p(\boldsymbol{\eta})$ the nuisance prior
and $p(\mathbf{y} \mid B, \boldsymbol{\eta})$ the likelihood defined by the simulator of {doc}`02_detector`.
```

The likelihood is a product of Poisson factors with means $\mu_k(B, \boldsymbol{\eta})$, but $\mu_k$ is itself the
output of the depletion, emission and response chain, so neither the likelihood nor its integral over
$\boldsymbol{\eta}$ is available in closed form. What is available is a sampler: we can draw
$(B, \boldsymbol{\eta}, \mathbf{y}) \sim \pi$ at will. Inference with this kind of model is called
*simulation-based inference* {cite:p}`inf:cranmer2020`.

```{prf:definition} Marginal posterior
:label: def-inf-posterior

The marginal posterior of burnup is

$$
p(B \mid \mathbf{y}) = \int p(B, \boldsymbol{\eta} \mid \mathbf{y})\, \mathrm{d}\boldsymbol{\eta}
= \frac{p(B) \int p(\mathbf{y} \mid B, \boldsymbol{\eta})\, p(\boldsymbol{\eta})\, \mathrm{d}\boldsymbol{\eta}}
       {\iint p(\mathbf{y} \mid B', \boldsymbol{\eta})\, p(B')\, p(\boldsymbol{\eta})\, \mathrm{d}\boldsymbol{\eta}\, \mathrm{d}B'}.
$$ (eq-inf-posterior)
```

Two features of {eq}`eq-inf-posterior` matter later. First, the nuisance is integrated out against its prior, so the
posterior depends on $p(\boldsymbol{\eta})$. Second, some nuisance components are not identifiable from the spectrum
alone, as the next example shows.

```{prf:example} Sensitivity and burnup are confounded in one peak
:label: ex-inf-confound

Keep only the net Cs-137 peak count $n_{137}$, and suppose $n_{137} \sim \mathrm{Poisson}(t_c\, s\, a_{137}(B))$ with
$a_{137}$ increasing in $B$. The likelihood depends on $(s, B)$ only through the product $s\, a_{137}(B)$, so
$(s, B)$ and $(c s, a_{137}^{-1}(a_{137}(B)/c))$ give the same distribution of $n_{137}$ for every $c > 0$. The
posterior of $B$ then inherits the full width of $p(s)$. The ratio of the Cs-134 and Cs-137 peak rates cancels the
common factor $s$, and an independent measurement of $s$ (the check source, giving $s_\mathrm{meas}$) pins it down
directly. The feature map used in the repository uses both.
```

## Amortisation

A classical sampler (MCMC, rejection ABC) answers one $\mathbf{y}$ at a time. An *amortised* method pays the
simulation and optimisation cost once and then answers every new spectrum with one function evaluation
{cite:p}`inf:papamakarios2016,inf:cranmer2020`. At the station this is the only workable option: the network must
keep pace with the pebble flow and, in chapter 6, run in fixed-point hardware.

Let $\mathbf{x} = g(\mathbf{y}, \mathbf{c})$ be the network input: a deterministic function of the spectrum and of
recorded covariates $\mathbf{c}$ (here $s_\mathrm{meas}$, the pass index, live time and the logged cooling time).
Under {eq}`eq-inf-joint`, augmented with the covariates, $(B, \mathbf{X})$ has a joint law that we can sample.

```{prf:definition} Amortised posterior and its risk
:label: def-inf-amortised

An *amortised posterior* is a parametric family of conditional densities $\{q_\theta(\cdot \mid \mathbf{x}) :
\theta \in \Theta\}$. Its *risk* under the log score is

$$
\mathcal{L}(\theta) = \mathbb{E}_{(B, \mathbf{X})}\left[ -\log q_\theta(B \mid \mathbf{X}) \right],
$$ (eq-inf-risk)

and, for $N$ simulated pairs $(B_j, \mathbf{x}_j)$, the empirical risk is
$\widehat{\mathcal{L}}_N(\theta) = N^{-1} \sum_{j=1}^N -\log q_\theta(B_j \mid \mathbf{x}_j)$.
```

The expectation in {eq}`eq-inf-risk` is over the *simulator's* joint distribution, not over the field. Everything
proved below is therefore a statement about the simulated population; whether it transfers to real pebbles is the
subject of {doc}`05_calibration`.

## Proper scoring rules

```{prf:definition} Scoring rule, proper, strictly proper
:label: def-inf-proper

Let $\mathcal{P}$ be a convex class of probability densities on $\mathbb{R}$. A *scoring rule* is a function
$S : \mathcal{P} \times \mathbb{R} \to (-\infty, \infty]$; $S(q, b)$ is the loss incurred by forecast $q$ when the
outcome is $b$ (lower is better). For $p \in \mathcal{P}$ write $S(q, p) = \mathbb{E}_{B \sim p}[S(q, B)]$. The rule
is *proper* relative to $\mathcal{P}$ if

$$
S(p, p) \le S(q, p) \qquad \text{for all } p, q \in \mathcal{P},
$$ (eq-inf-proper)

and *strictly proper* if in addition equality implies $q = p$ (almost everywhere).
```

A proper rule rewards honesty: a forecaster who believes $p$ cannot lower the expected loss by reporting anything
else. The *log score* is $S(q, b) = -\log q(b)$ {cite:p}`inf:gneiting2007`.

```{prf:lemma} Gibbs inequality
:label: lem-inf-gibbs

For densities $p, q$ on $\mathbb{R}$ with $p$ absolutely continuous with respect to $q$,

$$
\mathrm{KL}(p \,\|\, q) = \int p(b) \log \frac{p(b)}{q(b)}\, \mathrm{d}b \ \ge\ 0,
$$ (eq-inf-kl)

with equality if and only if $p = q$ almost everywhere.
```

```{prf:proof}
Use $\log u \le u - 1$ for $u > 0$, with equality only at $u = 1$. On the set $A = \{p > 0\}$,

$$
-\mathrm{KL}(p \,\|\, q) = \int_A p \log \frac{q}{p} \le \int_A p \left( \frac{q}{p} - 1 \right)
= \int_A q - 1 \le 0 .
$$

Equality in the first step requires $q/p = 1$ almost everywhere on $A$; equality in the second requires
$\int_A q = 1$, so $q = 0$ almost everywhere off $A$. Together, $p = q$ almost everywhere.
```

```{prf:theorem} The log score is strictly proper
:label: thm-inf-logscore

The log score is strictly proper relative to the class of densities $p$ with finite differential entropy
$H(p) = -\int p \log p$.
```

```{prf:proof}
If $p$ is not absolutely continuous with respect to $q$, then $q = 0$ on a set of positive $p$-probability and
$S(q, p) = \infty > S(p, p) = H(p)$. Otherwise

$$
S(q, p) - S(p, p) = \int p(b) \left( -\log q(b) + \log p(b) \right) \mathrm{d}b = \mathrm{KL}(p \,\|\, q),
$$

which is non-negative and vanishes only for $q = p$ by {prf:ref}`lem-inf-gibbs`.
```

```{prf:remark} The continuous ranked probability score
:label: rem-inf-crps

For a forecast with distribution function $F$, the CRPS is

$$
\mathrm{CRPS}(F, b) = \int_{-\infty}^{\infty} \left( F(z) - \mathbf{1}\{b \le z\} \right)^2 \mathrm{d}z ,
$$ (eq-inf-crps)

strictly proper relative to distributions with finite first moment {cite:p}`inf:gneiting2007`. Unlike the log score
it is measured in the units of $B$ and is finite even for a forecast that puts zero density on the outcome. For a
Gaussian forecast $\mathcal{N}(\mu, \sigma^2)$ and $z = (b - \mu)/\sigma$,
$\mathrm{CRPS} = \sigma \left[ z\,(2\Phi(z) - 1) + 2\varphi(z) - \pi^{-1/2} \right]$, the expression implemented
in `calibration/run_T4_1.py` (`crps_gauss`). The repository trains with the log score and reports CRPS as a
diagnostic.
```

## The Gaussian heteroscedastic head

All networks in the repository output two numbers per input and interpret them as the mean and log-variance of a
Gaussian {cite:p}`inf:lakshminarayanan2017`.

```{prf:definition} Gaussian heteroscedastic posterior
:label: def-inf-gauss

Given a network $\mathbf{x} \mapsto (\mu_\theta(\mathbf{x}), \sigma_\theta(\mathbf{x}))$ with
$\sigma_\theta > 0$, set $q_\theta(B \mid \mathbf{x}) = \mathcal{N}(B;\, \mu_\theta(\mathbf{x}),
\sigma_\theta^2(\mathbf{x}))$. Its per-example negative log-likelihood is

$$
\ell_\theta(\mathbf{x}, B) = \tfrac12 \log\!\left(2\pi \sigma_\theta^2(\mathbf{x})\right)
+ \frac{\left(B - \mu_\theta(\mathbf{x})\right)^2}{2 \sigma_\theta^2(\mathbf{x})} .
$$ (eq-inf-nll)
```

"Heteroscedastic" means that $\sigma_\theta$ depends on $\mathbf{x}$: a short count, a low-burnup pebble with a weak
Cs-134 line or an extrapolated sensitivity can be reported with a wider posterior. In the code the network emits raw
outputs $(o_1, o_2)$ and sets $\mu_\theta = c\, o_1$ and $\sigma_\theta^2 = c^2 e^{o_2}$ with $c = 100$ GWd/tHM
(`YS` in `posterior/t2_1_train.py`). The training loss is

$$
\tfrac12 o_2 + \tfrac12 \left( B/c - o_1 \right)^2 e^{-o_2}
= \ell_\theta(\mathbf{x}, B) - \tfrac12 \log 2\pi - \log c ,
$$ (eq-inf-loss-code)

so it differs from {eq}`eq-inf-nll` by a constant and has the same minimisers. The reported NLL values are
{eq}`eq-inf-nll` in nats per row with $B$ in GWd/tHM.

```{prf:proposition} The Gaussian head learns the first two conditional moments
:label: prop-inf-moments

Suppose $\mathbb{E}[B^2] < \infty$ and let $m(\mathbf{x}) = \mathbb{E}[B \mid \mathbf{X} = \mathbf{x}]$ and
$v(\mathbf{x}) = \operatorname{Var}[B \mid \mathbf{X} = \mathbf{x}] > 0$. Over all measurable pairs
$(\mu(\cdot), \sigma(\cdot))$ with $\sigma > 0$, the expected loss $\mathbb{E}[\ell(\mathbf{X}, B)]$ is minimised by
$\mu = m$ and $\sigma^2 = v$, almost everywhere in $\mathbf{x}$. This holds whether or not $p(B \mid \mathbf{x})$ is
Gaussian.
```

```{prf:proof}
Condition on $\mathbf{X} = \mathbf{x}$. Since
$\mathbb{E}[(B - \mu)^2 \mid \mathbf{x}] = v(\mathbf{x}) + (m(\mathbf{x}) - \mu)^2$,

$$
\mathbb{E}[\ell \mid \mathbf{x}] = \tfrac12 \log(2\pi\sigma^2) + \frac{v(\mathbf{x}) + (m(\mathbf{x}) - \mu)^2}{2\sigma^2}.
$$

For fixed $\sigma$ this is minimised by $\mu = m(\mathbf{x})$. With $\tau = \sigma^2$, the remaining function
$\tfrac12 \log \tau + v/(2\tau)$ has derivative $(\tau - v)/(2\tau^2)$, negative for $\tau < v$ and positive for
$\tau > v$, so its unique minimiser is $\tau = v(\mathbf{x})$. Minimising pointwise in $\mathbf{x}$ minimises the
expectation.
```

The proposition is the reason why a Gaussian head is useful even when the true posterior is skewed: the mean and
standard deviation are still correct, but the *shape* is not, so $\mu \pm z\sigma$ need not have the nominal
coverage. Fixing the quantile is the job of conformal calibration in {doc}`05_calibration`.

## Recovery of the true conditional

```{prf:theorem} Minimising expected NLL recovers the posterior
:label: thm-inf-recovery

Let $(B, \mathbf{X})$ have joint density with conditional $p(B \mid \mathbf{x})$, and assume the conditional
entropy $H(B \mid \mathbf{X}) = \mathbb{E}[-\log p(B \mid \mathbf{X})]$ is finite. Then for every $\theta$

$$
\mathcal{L}(\theta) = H(B \mid \mathbf{X})
+ \mathbb{E}_{\mathbf{X}}\!\left[ \mathrm{KL}\!\left( p(\cdot \mid \mathbf{X}) \,\|\, q_\theta(\cdot \mid \mathbf{X}) \right) \right].
$$ (eq-inf-decomp)

Consequently $\mathcal{L}(\theta) \ge H(B \mid \mathbf{X})$, and if the family contains the true conditional, i.e.
$q_{\theta^\star}(\cdot \mid \mathbf{x}) = p(\cdot \mid \mathbf{x})$ for almost every $\mathbf{x}$, then the
minimisers of $\mathcal{L}$ are exactly the $\theta$ with $q_\theta(\cdot \mid \mathbf{x}) = p(\cdot \mid \mathbf{x})$
for almost every $\mathbf{x}$.
```

```{prf:proof}
By the tower property, $\mathcal{L}(\theta) = \mathbb{E}_{\mathbf{X}} \big[ \mathbb{E}[-\log q_\theta(B \mid
\mathbf{X}) \mid \mathbf{X}] \big]$. For fixed $\mathbf{x}$, the inner expectation is the expected log score
$S(q_\theta(\cdot \mid \mathbf{x}), p(\cdot \mid \mathbf{x}))$, and by the proof of {prf:ref}`thm-inf-logscore`

$$
S(q_\theta(\cdot \mid \mathbf{x}), p(\cdot \mid \mathbf{x})) = H(p(\cdot \mid \mathbf{x}))
+ \mathrm{KL}(p(\cdot \mid \mathbf{x}) \,\|\, q_\theta(\cdot \mid \mathbf{x})).
$$

Taking the expectation over $\mathbf{X}$ gives {eq}`eq-inf-decomp`; the finiteness of $H(B \mid \mathbf{X})$ makes the
subtraction legitimate. The KL term is non-negative, which gives the lower bound. It is zero if and only if the KL
divergence vanishes for almost every $\mathbf{x}$, i.e. by {prf:ref}`lem-inf-gibbs` if and only if
$q_\theta(\cdot \mid \mathbf{x}) = p(\cdot \mid \mathbf{x})$ almost everywhere. If such a $\theta^\star$ exists, the
minimum value is $H(B \mid \mathbf{X})$ and is attained exactly at those $\theta$.
```

```{prf:remark} What the theorem does not say
:label: rem-inf-gaps

The theorem is a population statement. A trained network differs from $p(\cdot \mid \mathbf{x})$ through
(i) *approximation* error (the family may not contain the posterior; a Gaussian head contains it only if the
posterior is Gaussian, and then by {prf:ref}`prop-inf-moments`), (ii) *estimation* error ($\widehat{\mathcal{L}}_N$
replaces $\mathcal{L}$) and (iii) *optimisation* error. All three appear as a positive excess
$\mathbb{E}[\mathrm{KL}]$ in {eq}`eq-inf-decomp`. Two models evaluated on the same inputs $\mathbf{X}$ share the term
$H(B \mid \mathbf{X})$, so the difference of their test NLLs estimates the difference of their expected KL
divergences. Models with different inputs do not share it; {prf:ref}`thm-inf-information` handles that case.
```

## Nuisance parameters and marginalisation

```{prf:proposition} Marginalisation by training
:label: prop-inf-marginal

Let the training pairs be drawn as $B \sim p(B)$, $\boldsymbol{\eta} \sim p(\boldsymbol{\eta})$,
$\mathbf{y} \sim p(\mathbf{y} \mid B, \boldsymbol{\eta})$, $\mathbf{x} = g(\mathbf{y}, \mathbf{c})$, and discard
$\boldsymbol{\eta}$ except through $\mathbf{c}$. Then the minimiser of {eq}`eq-inf-risk` over a sufficiently rich
family is

$$
q^\star(B \mid \mathbf{x}) = \int p(B \mid \mathbf{x}, \boldsymbol{\eta})\, p(\boldsymbol{\eta} \mid \mathbf{x})\, \mathrm{d}\boldsymbol{\eta}
= p(B \mid \mathbf{x}),
$$ (eq-inf-marginal)

the posterior with the nuisance integrated out against its conditional distribution given the input.
```

```{prf:proof}
The pair $(B, \mathbf{X})$ produced by the procedure has the marginal law of $(B, \mathbf{X})$ under the joint of
$(B, \boldsymbol{\eta}, \mathbf{X})$; its conditional $p(B \mid \mathbf{x})$ equals the integral in
{eq}`eq-inf-marginal` by the law of total probability. Apply {prf:ref}`thm-inf-recovery` to $(B, \mathbf{X})$.
```

No integral over $\boldsymbol{\eta}$ is ever computed: drawing a fresh nuisance for each training example performs
the marginalisation. The price is that the answer depends on the nuisance prior. If $s$ is not part of
$\mathbf{x}$, then $p(s \mid \mathbf{x})$ is essentially the training prior of $s$ (sharpened only by what the
spectrum reveals), and a station whose sensitivity sits elsewhere violates the assumptions of the posterior. If
$s_\mathrm{meas}$ is part of $\mathbf{x}$, then $p(s \mid \mathbf{x})$ is concentrated near $s_\mathrm{meas}$ and the
dependence on the prior of $s$ largely disappears. Both cases are measured in {doc}`05_calibration`.

In the repository (`posterior/t2_1_train_v2.py`, `raw_train`), each of the 6009 training rows of
`posterior/split.json` is regenerated $K = 6$ times. Per pebble and per regeneration, $s \sim \mathcal{U}[0.85, 1.15]$
and $s_\mathrm{meas} = s\,(1 + \varepsilon)$ with $\varepsilon \sim \mathcal{N}(0, 0.02^2)$ (the check-source error);
fresh Poisson noise is drawn for every spectrum. Burnup, cooling time and pass index are those of the stored row, so
the prior over $(B, t_\mathrm{cool})$ is the empirical distribution of the toy set, whose cooling times are uniform on
$[6, 72]$ h (`COOL_RANGE` in `measurement/gen_spectra.py`). The cooling time enters the peak fit (templates at the
logged cooling) but is not a network input, so its residual effect on the features is marginalised. The result is
36054 training rows (`fit.train_rows` in `results/T2.1.json`).

```{prf:remark} Building the symmetry in
:label: rem-inf-equivariance

Expected peak counts scale linearly in $s$, so the rate $n / (s_\mathrm{meas}\, f_\mathrm{live}\, t_c)$ is invariant
in $s$ up to the check-source error. The first T2.1 attempt fed raw template counts and $s_\mathrm{meas}$ and left the
network to learn the division; outside the training interval it failed, with conformal coverage 0.7653 at $s = 0.70$
and a mean test NLL of 2.3601 (superseded attempt in `results/T2.1.json`). The second attempt divides by
$s_\mathrm{meas}$ before the network and reaches a mean test NLL of 1.9571 over the five test sensitivities.
```

## Peak features versus full spectra

Two input representations are compared in the repository.

- **T2.1 (peak features).** $\mathbf{x} \in \mathbb{R}^6$: the arcsinh of the sensitivity-corrected Cs-137 and
  Cs-134 rates (scaled by the median rate $R_0 = 29.08$), $1/\sqrt{n_{137}}$ and $1/\sqrt{n_{134}}$ (which tell the
  network the Poisson precision), the pass index divided by 10, and $s_\mathrm{meas}$. The counts come from a Poisson
  maximum-likelihood template fit at the logged cooling time (`measurement/peaks.py`, `ml_cs137`). The network is an
  MLP 6-256-256-256-2 with SiLU activations.
- **T2.2 (full spectrum).** The 1024-bin HPGe spectrum, background-subtracted and divided by
  $s_\mathrm{meas}\, f_\mathrm{live}\, t_c$, passes through two 1D convolutions (1 to 16 to 32 channels, kernel 7),
  adaptive average pooling to 16 positions and a fully connected layer of width 64 that also receives
  $5(s_\mathrm{meas} - 1)$ and the log total count; 36834 parameters (`results/T2.2.json`).

```{prf:definition} Statistic and Bayesian sufficiency
:label: def-inf-sufficient

A *statistic* is a measurable map $T$ of the data. $T$ is *sufficient for $B$* (under the given prior) if
$p(B \mid \mathbf{Y}) = p(B \mid T(\mathbf{Y}))$ almost surely.
```

```{prf:theorem} Coarser inputs cannot lower the Bayes risk
:label: thm-inf-information

Let $\mathbf{Y}$ be any input and $\mathbf{X} = T(\mathbf{Y})$ a statistic, with $H(B \mid \mathbf{Y})$ and
$H(B \mid \mathbf{X})$ finite. Then

$$
H(B \mid \mathbf{Y}) \le H(B \mid \mathbf{X}),
$$ (eq-inf-dpi)

with equality if and only if $T$ is sufficient for $B$. Since the minimum of {eq}`eq-inf-risk` is the conditional
entropy of the target given the input, the best achievable expected NLL with input $\mathbf{Y}$ is no larger than with
input $\mathbf{X}$.
```

```{prf:proof}
The function $q(b \mid \mathbf{y}) := p(b \mid T(\mathbf{y}))$ is a conditional density in $b$ for every
$\mathbf{y}$, so it is an admissible forecast based on $\mathbf{Y}$. By {eq}`eq-inf-decomp` with input $\mathbf{Y}$,

$$
H(B \mid \mathbf{X}) = \mathbb{E}[-\log p(B \mid T(\mathbf{Y}))]
= H(B \mid \mathbf{Y}) + \mathbb{E}_{\mathbf{Y}}\!\left[ \mathrm{KL}\!\left( p(\cdot \mid \mathbf{Y}) \,\|\, p(\cdot \mid T(\mathbf{Y})) \right) \right]
\ge H(B \mid \mathbf{Y}).
$$

The gap is zero if and only if the KL term vanishes almost surely, that is, if and only if
$p(B \mid \mathbf{Y}) = p(B \mid T(\mathbf{Y}))$ almost surely, which is sufficiency. The gap equals the conditional
mutual information $I(B; \mathbf{Y} \mid \mathbf{X})$ {cite:p}`inf:cover2006`.
```

The theorem applies to nested inputs only. The T2.1 input is computed from the spectrum *and* from covariates the CNN
does not receive (the pass index; the logged cooling time inside the template fit), so the two inputs are not nested
and no ordering of the Bayes risks follows. The R3.1 hybrid was designed to make them nested: it is the T2.2
attempt-3 CNN with the four T2.1 peak scalars and the pass index appended to the fully connected input (519 inputs,
37154 parameters, `posterior/r3_1/DESIGN.md`). Its input contains the T2.1 input, so by
{prf:ref}`thm-inf-information` its Bayes risk is at most that of T2.1.

```{list-table} Mean test NLL over the five test sensitivities (nats per row, $B$ in GWd/tHM)
:header-rows: 1
:name: tab-inf-nll

* - Model
  - Input
  - Mean NLL
  - NLL at $s = 1.00$
  - Source
* - T2.1 attempt 2
  - 6 peak features
  - 1.9571
  - 1.9440
  - `results/T2.1.json`
* - T2.2 attempt 3
  - spectrum, $s_\mathrm{meas}$, total counts
  - 2.9333
  - 2.5137
  - `results/T2.2.json`
* - R3.1 hybrid
  - spectrum plus T2.1 scalars and pass
  - 2.0843
  - 2.0465
  - `posterior/r3_1/results_R3_1.json`
```

```{prf:remark} R3.1 is a recorded negative result
:label: rem-inf-r31

The pre-registered rule in `posterior/r3_1/DESIGN.md` was: if the hybrid's mean NLL lies within 0.05 of the T2.1
value, record "negative: spectra add no information at toy scale"; otherwise record "failed: training defect
suspected" and open T2.2b. The hybrid's mean NLL exceeds the T2.1 value by 0.1272, and the recorded verdict is
"failed: training defect suspected" (`posterior/r3_1/REPORT.md`). By {prf:ref}`thm-inf-information` a hybrid at its
optimum cannot be worse than T2.1, so the excess is approximation, estimation or optimisation error
({prf:ref}`rem-inf-gaps`), not missing information. The gap persists in distribution ($s = 1.00$: 2.0465 against
1.9440), so it is not caused only by sensitivity extrapolation. Whether the full spectrum carries information
beyond the peak features at toy scale therefore remains open; what the record establishes is that the CNN variants
trained so far do not extract it.
```

```{figure} ../_static/img/fig_posterior_example.png
:name: fig-inf-posterior-example
:width: 100%
:alt: Amortised posterior for one test pebble against its true burnup, and posterior mean against truth

Amortised posterior for one test pebble against its true burnup (left), and posterior mean against truth for all
test rows (right).
```

## In the code

```{list-table}
:header-rows: 1
:widths: 40 60

* - Concept
  - Implementation
* - Simulator $p(\mathbf{y} \mid B, \boldsymbol{\eta})$, toy prior
  - `measurement/gen_spectra.py` (`gen_spectra_nb`, `COOL_RANGE`, `COUNT_S`)
* - Peak statistic $T(\mathbf{y})$
  - `measurement/peaks.py` (`ml_cs137`, template fit at logged cooling)
* - Clustered split (train, cal, test by pebble)
  - `posterior/make_split.py`, `posterior/split.json`
* - Nuisance marginalisation by regeneration ({prf:ref}`prop-inf-marginal`)
  - `posterior/t2_1_train_v2.py` (`raw_train`, $K = 6$)
* - Feature map of T2.1
  - `posterior/t2_1_train_v2.py` (`feats2`)
* - Gaussian head, loss {eq}`eq-inf-loss-code`, NLL {eq}`eq-inf-nll`
  - `posterior/t2_1_train_v2.py` (`fit`), `posterior/t2_1_train.py` (`predict`, `nll`)
* - Test sets at fixed $s$
  - `posterior/testsets.py`, `posterior/t2_1_eval_v2.py`, `results/T2.1.json`
* - CNN on spectra (T2.2)
  - `posterior/t2_2/common2.py` (`CNN`), `posterior/t2_2/common3.py` (`preprocess3`), `posterior/t2_2/evaluate3.py`,
    `results/T2.2.json`
* - Hybrid (R3.1)
  - `posterior/r3_1/DESIGN.md`, `posterior/r3_1/train.py`, `posterior/r3_1/REPORT.md`,
    `posterior/r3_1/results_R3_1.json`
```

## Exercises

1. Verify {eq}`eq-inf-loss-code` and show that the constant is $\tfrac12 \log 2\pi + \log 100 \approx 5.524$ nats.
   Why does the choice of $c$ not change the trained network (up to the optimiser's behaviour)?
2. Show that the squared error $S(q, b) = (b - \mathbb{E}_q[B])^2$ is proper but not strictly proper. Which
   property of $q$ can it not distinguish?
3. Let $p(B \mid \mathbf{x})$ be the equal mixture of $\mathcal{N}(-1, 0.1^2)$ and $\mathcal{N}(1, 0.1^2)$. Compute
   the Gaussian-head optimum from {prf:ref}`prop-inf-moments` and the probability that $B$ falls in
   $\mu \pm 1.645\sigma$. Compare with 0.90.
4. In {prf:ref}`ex-inf-confound`, take $s \sim \mathcal{U}[a, b]$ unobserved and $a_{137}(B) = \kappa B$. Write the
   marginal likelihood of $B$ given $n_{137}$ as an integral over $s$, and show that conditioning on a second peak
   with $a_{134}(B) = \kappa' B^2$ removes the dependence on $s$ from the rate ratio.
5. Prove that $H(B \mid \mathbf{X}) - H(B \mid \mathbf{Y}) = I(B; \mathbf{Y} \mid \mathbf{X})$ when
   $\mathbf{X} = T(\mathbf{Y})$, starting from the chain rule for mutual information.
6. Using {numref}`tab-inf-nll` and {prf:ref}`rem-inf-gaps`, explain why the difference between the T2.1 and R3.1
   test NLLs is a lower bound on the extra expected KL divergence of R3.1, while the difference between T2.1 and
   T2.2 admits no such interpretation.
7. Derive the closed form of the Gaussian CRPS in {prf:ref}`rem-inf-crps`, using
   $\mathrm{CRPS}(F, b) = \mathbb{E}|Z - b| - \tfrac12 \mathbb{E}|Z - Z'|$ for $Z, Z'$ independent with law $F$.

