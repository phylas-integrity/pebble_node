# Drift detection with CUSUM

The burnup estimate of chapter 3 depends on the detector sensitivity $s$, and the station knows $s$ only through a
check-source reading $s_\mathrm{meas}$ taken at a fixed cadence. Between two readings the true sensitivity can step
(a gain shift, a temperature change, a damaged crystal), and every burnup estimate until the next reading is biased
by the size of the step. This chapter asks whether the stream of pebble measurements itself can reveal such a step
before the next check.

The question is a sequential change-point problem. We set it up, derive the CUSUM procedure of {cite:t}`mon:page1954`
from the log-likelihood ratio, show that it is a sequence of Wald tests, define the two performance measures that
govern every detection scheme, and state the optimality theorems of {cite:t}`mon:lorden1971` and
{cite:t}`mon:moustakides1986`. The Gaussian special case then gives a formula for the detection delay, and the formula
explains the verdict "not achievable" recorded for T6.1 and T6.2. The standard reference for the whole chapter is
{cite:t}`mon:basseville1993`.

Notation in this chapter: $t = 1, 2, \dots$ counts pebbles in the stream, $x_t$ is the monitored quantity of pebble
$t$, $f_0$ and $f_1$ are its densities before and after the change, $l_t$ the log-likelihood ratio, $S_t$ the CUSUM
statistic, $h$ the threshold and $k$ the reference value. $\mathbb{P}_\infty$ and $\mathbb{E}_\infty$ refer to a
stream with no change, $\mathbb{P}_\nu$ and $\mathbb{E}_\nu$ to a change at pebble $\nu$.

## The change-point problem

```{prf:definition} Change-point model
:label: def-mon-changepoint

Let $\nu \in \{1, 2, \dots\} \cup \{\infty\}$. Under $\mathbb{P}_\nu$ the observations $x_1, x_2, \dots$ are
independent, $x_t$ has density $f_0$ for $t < \nu$ and density $f_1$ for $t \ge \nu$; $\nu = \infty$ means no change.
The densities are known and $f_0 \ne f_1$. A *detection procedure* is a stopping time $\tau$ of the filtration
$\mathcal{F}_t = \sigma(x_1, \dots, x_t)$: the decision to alarm at pebble $t$ uses only $x_1, \dots, x_t$.
```

```{prf:example} A sensitivity step in the station
:label: ex-mon-step

In T6.1 the monitored quantity is the sensitivity-normalised Cs-137 rate of pebble $t$,
$x_t = n_{137,t} / (s_\mathrm{meas}\, \omega_t)$, with $n_{137,t}$ the net peak count and $\omega_t$ the live fraction (count time fixed at 20 s),
standardised by a pass-conditional mean $m_p$ and standard deviation $d_p$ from the training split:
$z_t = (x_t - m_p)/d_p$. Expected counts are proportional to the true sensitivity. If the true sensitivity steps from
$s$ to $(1 + \varepsilon)s$ at pebble $\nu$ while $s_\mathrm{meas}$ is unchanged, then $x_t$ is multiplied by
$1 + \varepsilon$ in expectation and the mean of $z_t$ moves by

$$
\delta_t(\varepsilon) = \varepsilon\, \frac{m_{p_t}}{d_{p_t}}.
$$ (eq-mon-zshift)

Averaged over the pass mix of the stream, `results/T6.1.json` records a mean shift of 0.1844 for $\varepsilon = 0.05$,
that is $\bar{\delta}(\varepsilon) \approx 3.688\,\varepsilon$.
```

The model of {prf:ref}`def-mon-changepoint` is an idealisation: in the station the pre-change $z_t$ are not exactly
i.i.d. (the pass mix and the check-source error vary), and $f_1$ is known only up to $\varepsilon$. The theory below
is for the ideal model; the last two sections measure how far the station is from it.

## The log-likelihood ratio and the CUSUM recursion

```{prf:definition} Log-likelihood ratio
:label: def-mon-llr

For an observation $x$ with $f_0(x) > 0$, the log-likelihood ratio is $l(x) = \log\big(f_1(x)/f_0(x)\big)$, and
$l_t = l(x_t)$. The Kullback-Leibler divergence of $f_1$ from $f_0$ is

$$
I = \mathrm{KL}(f_1 \,\Vert\, f_0) = \mathbb{E}_1\big[l(x)\big] = \int f_1 \log \frac{f_1}{f_0}.
$$ (eq-mon-kl)
```

Under $f_0$ the mean of $l$ is $-\mathrm{KL}(f_0 \Vert f_1) < 0$ and under $f_1$ it is $I > 0$ (Gibbs' inequality,
strict because $f_0 \ne f_1$). Moreover $\mathbb{E}_0[e^{l(x)}] = \int f_1 = 1$ whenever $f_1$ vanishes where $f_0$
does; we assume this throughout.

If the change time $\nu = j$ were known, the log-likelihood ratio of "change at $j$" against "no change" given
$x_1, \dots, x_t$ would be $\Lambda_j^t = \sum_{i=j}^{t} l_i$. Not knowing $j$, we maximise over it.

```{prf:lemma} CUSUM as a maximised likelihood ratio
:label: lem-mon-max

Define $S_0 = 0$ and

$$
S_t = \max\big(0,\; S_{t-1} + l_t\big), \qquad t \ge 1.
$$ (eq-mon-cusum)

Then for every $t \ge 0$,

$$
S_t = \max_{1 \le j \le t + 1} \sum_{i=j}^{t} l_i ,
$$ (eq-mon-cusum-max)

with the empty sum ($j = t + 1$) equal to zero.
```

```{prf:proof}
Induction on $t$. For $t = 0$ both sides are $0$. Suppose {eq}`eq-mon-cusum-max` holds at $t - 1$. Then
$\max_{1 \le j \le t} \sum_{i=j}^{t} l_i = \max_{1 \le j \le t} \sum_{i=j}^{t-1} l_i + l_t = S_{t-1} + l_t$, and
including $j = t + 1$ adds the candidate $0$, which gives $\max(0, S_{t-1} + l_t) = S_t$.
```

So $S_t$ is the log of the generalised likelihood ratio of "a change has happened at some $j \le t$" against "no
change", with the convention that "change at $t + 1$" (not yet) is always a candidate. It is computable with one
addition and one comparison per pebble.

```{prf:algorithm} One-sided CUSUM
:label: alg-mon-cusum

**Inputs** threshold $h > 0$; stream $x_1, x_2, \dots$; log-likelihood ratio $l$

**Output** alarm time $\tau_h$

1. $S \leftarrow 0$, $t \leftarrow 0$
2. Repeat:
    1. $t \leftarrow t + 1$, observe $x_t$
    2. $S \leftarrow \max(0, S + l(x_t))$
    3. If $S > h$: return $\tau_h = t$
```

## CUSUM as repeated sequential probability ratio tests

```{prf:definition} Sequential probability ratio test
:label: def-mon-sprt

Given thresholds $a < 0 < b$, the SPRT of {cite:t}`mon:wald1945` for $f_0$ against $f_1$ observes
$x_1, x_2, \dots$, accumulates $\Lambda_t = \sum_{i \le t} l_i$, and stops at the first $t$ with
$\Lambda_t \notin (a, b)$, accepting $f_1$ if $\Lambda_t \ge b$ and $f_0$ if $\Lambda_t \le a$.
```

```{prf:proposition} CUSUM restarts an SPRT each time it accepts the null
:label: prop-mon-sprt

Run an SPRT with $a = 0$ and $b = h$ (with the inequality at $b$ taken strict). Each time it accepts $f_0$, start a
fresh SPRT at the next observation. The first time one of these tests accepts $f_1$ is the CUSUM alarm time
$\tau_h$ of {prf:ref}`alg-mon-cusum`.
```

```{prf:proof}
Between two consecutive times at which $S_t = 0$, the recursion {eq}`eq-mon-cusum` never applies the maximum with
$0$, so $S_t$ equals the running sum of $l_i$ since the last zero, which is the statistic $\Lambda$ of the SPRT
started there. The SPRT accepts $f_0$ exactly when that sum first falls to $0$ or below, which is when $S_t$ is reset
to $0$; it accepts $f_1$ exactly when the sum exceeds $h$, which is the CUSUM alarm.
```

This is the reading of {cite:t}`mon:page1954`: inspection proceeds as a series of tests, and a test that finds no
evidence of a change is abandoned and restarted rather than allowed to accumulate a negative balance. The
reflection at $0$ is what keeps the procedure ready for a change at any time; without it, a long in-control stretch
would drive the sum far below $0$ and the delay after a late change would grow without bound.

## Performance measures

A detection procedure trades two errors: alarms when nothing happened and delay when something did.

```{prf:definition} Average run length to false alarm
:label: def-mon-arl

The *in-control average run length* of a stopping time $\tau$ is $\mathrm{ARL}_0(\tau) = \mathbb{E}_\infty[\tau]$.
For a constraint $\gamma > 1$, the class of admissible procedures is
$\mathcal{C}_\gamma = \{\tau : \mathbb{E}_\infty[\tau] \ge \gamma\}$.
```

```{prf:definition} Worst-case detection delay (Lorden's criterion)
:label: def-mon-lorden

The *worst-case conditional delay* of $\tau$ is

$$
\bar{D}(\tau) = \sup_{\nu \ge 1}\; \mathop{\mathrm{ess\,sup}}\; \mathbb{E}_\nu\big[(\tau - \nu + 1)^+ \,\big|\, \mathcal{F}_{\nu - 1}\big].
$$ (eq-mon-lorden)

*Lorden's problem* is to minimise $\bar{D}(\tau)$ over $\tau \in \mathcal{C}_\gamma$.
```

The criterion {eq}`eq-mon-lorden` is pessimistic twice: over the change time $\nu$, and over the history
$x_1, \dots, x_{\nu - 1}$ before it. It asks for a guarantee that no unlucky past can spoil. For the CUSUM the
second supremum is easy to evaluate.

```{prf:lemma} Worst case of the CUSUM
:label: lem-mon-worst

For the CUSUM, $\bar{D}(\tau_h) = \mathbb{E}_1[\tau_h]$: the worst case is a change at the first observation.
```

```{prf:proof}
Given $\mathcal{F}_{\nu-1}$ with no alarm yet, the post-change path is the recursion {eq}`eq-mon-cusum` started from
$S_{\nu-1} \in [0, h]$ and driven by i.i.d. $f_1$ observations. The map $S_{\nu-1} \mapsto S_t$ is nondecreasing for
every $t \ge \nu$ and every realisation, since $\max(0, \cdot + l_t)$ is nondecreasing. A larger start therefore
crosses $h$ no later, and the conditional delay is largest for $S_{\nu-1} = 0$, which is the law of
$\tau_h$ under $\mathbb{P}_1$. If an alarm has already occurred, $(\tau - \nu + 1)^+ = 0$.
```

```{prf:remark} The measures used in the repository
:label: rem-mon-repo-measures

T6.1 and T6.2 do not report $\mathrm{ARL}_0$ and $\bar{D}$ directly; they report finite-horizon versions suited to
a station with periodic checks. The CUSUM is reset at every check-source reading and after every alarm (an alarm
triggers an extra reading). The false-alarm measure is the number of in-control alarms per day (FPR/day), with an
exact Poisson confidence interval over 8000 simulated days; with resets, alarms per day are roughly the throughput
divided by the in-control run length when that run length is much longer than a check interval. The detection
measure is the true-positive rate (TPR): the probability that the alarm falls at or after the onset $\nu$ and before
the next periodic check, with $\nu$ uniform over the interval after a check. The mean delay is reported among the
detected streams only, so it is a conditional, not a worst-case, delay.
```

## Optimality

The first result says how the threshold controls false alarms. It needs no asymptotics.

```{prf:lemma} False-alarm bound
:label: lem-mon-arl-bound

For every $h > 0$, $\mathbb{E}_\infty[\tau_h] \ge e^h$.
```

```{prf:proof}
Let $R_0 = 0$ and $R_t = (1 + R_{t-1})\, e^{l_t}$, so that $R_t = \sum_{j=1}^{t} \exp\big(\sum_{i=j}^{t} l_i\big)$.
Under $\mathbb{P}_\infty$, $l_t$ is independent of $\mathcal{F}_{t-1}$ and $\mathbb{E}_\infty[e^{l_t}] = 1$, hence
$\mathbb{E}_\infty[R_t \mid \mathcal{F}_{t-1}] = 1 + R_{t-1}$, and $R_t - t$ is a martingale with mean $0$.
If $\mathbb{P}_\infty(\tau_h = \infty) > 0$ the claim is trivial, so let $\tau_h < \infty$ almost surely. Optional
stopping at the bounded time $\tau_h \wedge n$ gives $\mathbb{E}_\infty[R_{\tau_h \wedge n}] =
\mathbb{E}_\infty[\tau_h \wedge n]$, and since $R \ge 0$, Fatou's lemma gives
$\mathbb{E}_\infty[R_{\tau_h}] \le \liminf_n \mathbb{E}_\infty[\tau_h \wedge n] = \mathbb{E}_\infty[\tau_h]$.
At the alarm, by {eq}`eq-mon-cusum-max`, some $j$ has $\sum_{i=j}^{\tau_h} l_i = S_{\tau_h} > h$, and every term
of $R_{\tau_h}$ is positive, so $R_{\tau_h} > e^h$. Hence $\mathbb{E}_\infty[\tau_h] \ge e^h$.
```

The statistic $R_t$ in the proof is the Shiryaev-Roberts statistic, the sum where the CUSUM takes the maximum. The
bound is conservative: the overshoot of $S$ over $h$ makes the true $\mathrm{ARL}_0$ larger than $e^h$ by a factor
that depends on $f_0, f_1$ but not on $h$.

```{prf:corollary} Two-sided CUSUM
:label: cor-mon-two-sided

Let $S^+_t$ and $S^-_t$ be CUSUM statistics for two alternatives $f_1^+$ and $f_1^-$ (an upward and a downward
shift), and alarm at $\tau = \inf\{t : \max(S^+_t, S^-_t) > h\}$. Then $\mathbb{E}_\infty[\tau] \ge e^h / 2$.
```

```{prf:proof}
With $R^\pm$ built as above for each alternative, $R^+_t + R^-_t - 2t$ is a $\mathbb{P}_\infty$ martingale, and at
the alarm $R^+_\tau + R^-_\tau > e^h$. The argument of {prf:ref}`lem-mon-arl-bound` gives
$2\,\mathbb{E}_\infty[\tau] \ge e^h$.
```

The next theorem gives the delay and shows that nothing can do essentially better.

```{prf:theorem} Asymptotic optimality of CUSUM (Lorden 1971)
:label: thm-mon-lorden

Assume $0 < I < \infty$. Then:

1. For the CUSUM with threshold $h$, $\mathbb{E}_\infty[\tau_h] \ge e^h$ and
   $\bar{D}(\tau_h) \le h/I + O(1)$ as $h \to \infty$ (under a second-moment condition on $l$ under $f_1$).
2. For every family of stopping times with $\mathbb{E}_\infty[\tau] \ge \gamma$,

$$
\bar{D}(\tau) \;\ge\; \frac{\log \gamma}{I}\,\big(1 + o(1)\big), \qquad \gamma \to \infty.
$$ (eq-mon-lorden-lower)

Hence the CUSUM with $h = \log\gamma$ belongs to $\mathcal{C}_\gamma$ and attains

$$
\bar{D}(\tau_h) \;\sim\; \frac{\log \mathrm{ARL}_0}{\mathrm{KL}(f_1 \,\Vert\, f_0)} .
$$ (eq-mon-delay)
```

```{prf:proof}
*Sketch. Upper bound.* By {prf:ref}`lem-mon-worst`, $\bar{D}(\tau_h) = \mathbb{E}_1[\tau_h]$. Since
$S_t \ge \sum_{i \le t} l_i$, $\tau_h$ is no later than the one-sided test $N_h = \inf\{t : \sum_{i \le t} l_i > h\}$.
Wald's identity under $\mathbb{P}_1$ gives $I\,\mathbb{E}_1[N_h] = \mathbb{E}_1\big[\sum_{i \le N_h} l_i\big] =
h + \mathbb{E}_1[\text{overshoot}]$, and the expected overshoot is bounded in $h$ under the moment condition. Together
with {prf:ref}`lem-mon-arl-bound` this is part 1.

*Lower bound, key idea.* Fix $\epsilon > 0$ and a window length $m = (1 - \epsilon)\log\gamma / I$. Since
$\mathbb{E}_\infty[\tau] \ge \gamma$, the in-control stream cannot alarm often, and a counting argument yields a
change time $\nu$ with $\mathbb{P}_\infty(\nu \le \tau < \nu + m \mid \tau \ge \nu)$ of order at most $m/\gamma$. On
the window the log-likelihood ratio of $\mathbb{P}_\nu$ to $\mathbb{P}_\infty$ is $\sum_{i=\nu}^{\nu+m-1} l_i$,
which by the law of large numbers is close to $mI = (1 - \epsilon)\log\gamma$ under $\mathbb{P}_\nu$. Changing
measure, $\mathbb{P}_\nu(\tau < \nu + m) \lesssim \gamma^{1-\epsilon} \cdot m / \gamma \to 0$, so the delay at that
$\nu$ is at least about $m$. Letting $\epsilon \to 0$ gives {eq}`eq-mon-lorden-lower`. The full argument, which
builds a detection rule from a one-sided test and also covers part 1, is in {cite:t}`mon:lorden1971`.
```

The asymptotic statement was sharpened to an exact one.

```{prf:theorem} Exact optimality of CUSUM (Moustakides 1986)
:label: thm-mon-moustakides

In the model of {prf:ref}`def-mon-changepoint`, let $\gamma > 1$ and let $h$ be such that
$\mathbb{E}_\infty[\tau_h] = \gamma$. Then for every stopping time $\tau$ with $\mathbb{E}_\infty[\tau] \ge \gamma$,

$$
\bar{D}(\tau) \;\ge\; \bar{D}(\tau_h).
$$ (eq-mon-moustakides)

That is, the CUSUM solves Lorden's problem exactly.
```

```{prf:proof}
*Key idea only.* Two observations carry the argument of {cite:t}`mon:moustakides1986`. First, by {prf:ref}`lem-mon-worst` the CUSUM
is an *equaliser*: its conditional delay is the same function of $S_{\nu - 1}$ for every $\nu$, and its supremum is
attained at $S_{\nu-1} = 0$. Second, for an arbitrary $\tau$, Lorden's worst case is bounded below by a weighted
average of its conditional delays over $\nu$, with weights built from the CUSUM path under $\mathbb{P}_\infty$. This
turns the minimax problem into an optimal stopping problem for the Markov process $(S_t)$ with a constraint on
$\mathbb{E}_\infty[\tau]$, whose Lagrangian solution is to stop the first time $S_t$ exceeds a threshold. The
threshold rule with $\mathbb{E}_\infty[\tau_h] = \gamma$ meets the constraint with equality, and its weighted average
coincides with its worst case, so no admissible $\tau$ does better.
```

The two theorems are the reason the repository uses a CUSUM and not an ad hoc rule: for a known step and i.i.d.
data, no procedure with the same false-alarm rate detects faster in the worst case. If the CUSUM cannot reach a
target, no other detector working on the same statistic can either; the remaining freedom is in the choice of
statistic.

## The Gaussian mean shift

```{prf:example} CUSUM for a shift of a normal mean
:label: ex-mon-gauss

Let $f_0 = \mathcal{N}(0, 1)$ and $f_1 = \mathcal{N}(\delta, 1)$ with $\delta > 0$. Then

$$
l(z) = \delta z - \frac{\delta^2}{2} = \delta\,\Big(z - \frac{\delta}{2}\Big), \qquad
I = \mathrm{KL}(f_1 \,\Vert\, f_0) = \frac{\delta^2}{2}.
$$ (eq-mon-gauss-llr)

Dividing {eq}`eq-mon-cusum` by $\delta > 0$ gives the familiar form on the standardised scale,

$$
C_t = \max\big(0,\; C_{t-1} + z_t - k\big), \qquad k = \frac{\delta}{2}, \qquad \text{alarm when } C_t > h_z,
$$ (eq-mon-ck)

with $C_t = S_t/\delta$ and $h_z = h/\delta$. The reference value $k$ is half the shift the CUSUM is tuned to. By
{eq}`eq-mon-delay`, the worst-case delay is

$$
\bar{D} \;\approx\; \frac{2 \log \mathrm{ARL}_0}{\delta^2}.
$$ (eq-mon-gauss-delay)

On the $z$ scale the post-change drift of $C_t$ is $\delta - k = \delta/2$ per observation, so the delay is also
$h_z / (\delta - k)$ to first order; if the true shift $\delta'$ differs from the design shift $\delta$, the drift is
$\delta' - k$ and the delay $h_z/(\delta' - k)$ for $\delta' > k$.
```

The quadratic in {eq}`eq-mon-gauss-delay` is general. For a smooth family $f_\theta$ with Fisher information
$J(\theta)$, a second-order expansion of the divergence gives

$$
\mathrm{KL}(f_{\theta + \varepsilon} \,\Vert\, f_\theta) = \frac{\varepsilon^2}{2} J(\theta) + o(\varepsilon^2),
$$ (eq-mon-kl-small)

and {eq}`eq-mon-gauss-llr` is the case $J = 1$ for a location shift of a unit normal.

```{prf:corollary} Small steps need many observations
:label: cor-mon-small

Let the per-observation standardised shift be $\delta = c\,\varepsilon$ for a step of relative size $\varepsilon$.
At a fixed false-alarm level $\mathrm{ARL}_0 = \gamma$, any detection procedure has worst-case delay at least

$$
\bar{D} \;\gtrsim\; \frac{2\log\gamma}{c^2\, \varepsilon^2},
$$ (eq-mon-small)

so halving the step quadruples the number of pebbles needed, and the CUSUM attains this order.
```

```{prf:proof}
Combine {eq}`eq-mon-lorden-lower` with $I = \delta^2/2 = c^2\varepsilon^2/2$ from {eq}`eq-mon-gauss-llr`.
```

For the T6.1 statistic, $c \approx 3.688$ ({prf:ref}`ex-mon-step`), so a 5 percent step gives $\delta = 0.1844$ and
$I = 0.0170$ per pebble. Even at a modest $\gamma$ of $10^4$ pebbles, {eq}`eq-mon-small` asks for more than 500
pebbles of delay (computed here). A check interval of one day at 1020 pebbles per day leaves, on average, 510 pebbles
between a uniformly placed onset and the next check. The step is detected only when it happens early in the
interval, which is what "not achievable at TPR 0.95" means quantitatively.

## The monitor in the repository (T6.1)

T6.1 implements a two-sided version of {eq}`eq-mon-ck` on the $z_t$ of {prf:ref}`ex-mon-step`
(`monitoring/t6_1/DESIGN.md`):

$$
C^+_t = \max(0,\, C^+_{t-1} + z_t - k), \qquad C^-_t = \max(0,\, C^-_{t-1} - z_t - k),
\qquad \text{alarm when } \max(C^+_t, C^-_t) > h.
$$ (eq-mon-two-sided)

- The reference value is half the mean shift of a 5 percent step: $k = 0.0922$ (`results/T6.1.json`,
  `design_params.k`), the same for every cadence and throughput.
- Each periodic check (every hour, shift or day) and each alarm resets $C^\pm$ to $0$ and draws a fresh
  $s_\mathrm{meas}$ with 2 percent reading error.
- The threshold $h$ is the smallest value on a grid (step 0.25) whose in-control alarm rate is at most 0.08 per day
  over 3000 simulated days; the FPR is then re-estimated on 8000 independent in-control days.
- A step of +3, +5 or +10 percent in the *true* sensitivity starts at a uniform pebble in the interval and persists
  to the next check; TPR and delay come from 20000 streams per step.

The audit `monitoring/t6_2/AUDIT_F5.md` confirms what the step moves: the true sensitivity only. The value
$s_\mathrm{meas}$ used to normalise $x_t$ is drawn once per interval and is not changed at onset (it is redrawn only
after a pre-onset false alarm), so the step reaches $z_t$ as the factor $1 + \varepsilon$ of
{prf:ref}`ex-mon-step`. The monitor thus detects the gap between true and measured sensitivity, which is the fault
the check source would otherwise find at its next reading.

The recorded delays agree with the drift formula of {prf:ref}`ex-mon-gauss` wherever the step is detected well
inside the interval. With $\bar\delta(\varepsilon) = 3.688\,\varepsilon$, the predicted delay $h/(\bar\delta - k)$
(computed here from the recorded $h$ and $k$) is set against the recorded TPR and mean delay among detected streams
from `results/T6.1.json`:

```{list-table} T6.1 at the 1/day and 1/shift cadences: recorded threshold, TPR and mean delay among detected streams (results/T6.1.json), and the drift prediction $h/(\bar\delta - k)$ computed here.
:header-rows: 1
:name: tab-mon-t61

* - pebbles/day, cadence (interval)
  - $h$
  - step
  - predicted delay
  - recorded TPR
  - recorded mean delay
* - 1020, 1/day (1020)
  - 66.75
  - 5%
  - 724
  - 0.320
  - 396.0
* - 1020, 1/day (1020)
  - 66.75
  - 10%
  - 241
  - 0.733
  - 244.1
* - 1020, 1/shift (340)
  - 45.50
  - 10%
  - 165
  - 0.500
  - 137.0
* - 3800, 1/day (3800)
  - 176.00
  - 5%
  - 1909
  - 0.368
  - 1344.9
* - 3800, 1/day (3800)
  - 176.00
  - 10%
  - 636
  - 0.810
  - 708.0
* - 3800, 1/shift (1267)
  - 116.75
  - 10%
  - 422
  - 0.619
  - 422.4
```

Where the predicted delay is a fraction of the interval (10 percent steps) it matches the recorded mean delay to
within about 10 percent. Where it is comparable to or longer than the interval (5 percent steps), only streams with
an early onset and favourable noise are detected, the TPR falls to 0.32 to 0.37, and the recorded mean delay is
biased low by the conditioning on detection.

```{figure} ../_static/img/results_t6_cusum_tpr.png
:name: fig-mon-tpr
:width: 100%
:alt: T6.1 CUSUM true-positive rate versus sensitivity step size per cadence and throughput

True-positive rate within one check interval against the sensitivity step, per cadence and throughput, with 95
percent confidence intervals; the dotted line is the required 0.95. Source: `results/T6.1.json`.
```

```{prf:remark} Why the threshold grows with the interval
:label: rem-mon-h-grows

For i.i.d. in-control data, {prf:ref}`lem-mon-arl-bound` says $h$ need only grow like $\log \mathrm{ARL}_0$. The
recorded thresholds grow much faster: 66.75 at 1020 pebbles per interval and 176.00 at 3800 (`results/T6.1.json`),
a factor 2.6 for a factor 3.7 in length. The reason is a shared error, exactly as in chapter 4
({prf:ref}`lem-mp-random-effect`): the check-source reading error of 2 percent is common to every pebble of an
interval, so in control $z_t$ has an interval-wide mean offset of standard deviation about
$3.688 \times 0.02 \approx 0.074$, comparable to $k = 0.0922$. In the intervals where the offset exceeds $k$ in
magnitude, $C^\pm$ drifts upward linearly, and holding the alarm rate then requires $h$ proportional to the interval
length $L$. The delay $h/(\bar\delta - k)$ is then also proportional to $L$, the fraction of the interval it uses
does not shrink with throughput, and the TPR cannot approach 1 by measuring more pebbles. The T6.1 report states the
same reading: a persistent 2 percent reading error is itself a step of comparable size.
```

The recorded verdict (`monitoring/t6_1/REPORT.md`) is that no cadence among 1/h, 1/shift and 1/day reaches TPR at
least 0.95 at a 5 percent step with an FPR upper bound of at most 0.1 per day at both 1020 and 3800 pebbles per day:
"not achievable". The best 5 percent TPRs are 0.320 and 0.368 (1/day), and the best 10 percent TPR is 0.810. The
FPRs lie between 0.0725 and 0.0813 per day.

## A ratio statistic (T6.2)

T6.2 replaces $x_t$ by the ratio of the two caesium peaks,

$$
R_t = \frac{\max(n_{134,t}, 0)}{\max(n_{137,t}, 1)}, \qquad z_t = \operatorname{clip}\Big(\frac{R_t - m_p}{d_p}, -4, 4\Big),
$$ (eq-mon-ratio)

with $m_p, d_p$ again pass-conditional reference values from the training split, the same two-sided CUSUM, the same
threshold protocol and the same acceptance rule (`monitoring/t6_2/DESIGN.md`). The check-source reading is not used.

```{prf:proposition} The ratio is blind to a sensitivity step
:label: prop-mon-blind

If both expected peak counts are proportional to the sensitivity, $\mathbb{E}[n_{i,t}] = s\,\omega_t\, r_i(B_t)$, then
the noiseless ratio $\mathbb{E}[n_{134,t}] / \mathbb{E}[n_{137,t}] = r_{134}(B_t)/r_{137}(B_t)$ does not depend on
$s$. If moreover the law of $z_t$ is the same before and after the step ($f_1 = f_0$), then for every stopping time
$\tau$, every onset $\nu$ and every horizon $L$,

$$
\mathbb{P}_\nu(\nu \le \tau < L) = \mathbb{P}_\infty(\nu \le \tau < L),
$$ (eq-mon-blind)

so the probability of a "detection" equals the probability of a false alarm in the same window.
```

```{prf:proof}
The first claim is cancellation of $s\,\omega_t$. For the second, if $f_1 = f_0$ the sequences $(z_t)$ have the same
joint law under $\mathbb{P}_\nu$ and $\mathbb{P}_\infty$, and $\{\nu \le \tau < L\}$ is an event of that sequence.
```

In the count model of T6.2 the cancellation is not exact, because counts carry additive bias terms and a
count-dependent variance, so a step changes the ratio slightly. The audit (`monitoring/t6_2/AUDIT_F5.md`) measures a
median change of 0.0038 in log ratio for a 10 percent step, and here $I$ is close to $0$: by
{eq}`eq-mon-lorden-lower` the delay is unbounded for practical purposes. The recorded numbers
(`monitoring/t6_2/REPORT.md`) show exactly the behaviour of {eq}`eq-mon-blind`: at 1/day, a 5 percent sensitivity
step gives TPR 0.054 $[0.051, 0.057]$ at both throughputs, against a zero-offset chance level of 0.049 (1020 per day)
and 0.043 (3800 per day). The verdict is "not achievable", as for T6.1.

The ratio does see a change in the ratio itself. As a second fault, T6.2 multiplies the expected Cs-134 count by
$1 + \varepsilon$ with the sensitivity unchanged, a burnup-scale bias; with the fitted exponents 2.309 (Cs-134) and
0.991 (Cs-137), $\mathrm{d}\ln R/\mathrm{d}\ln B = 1.318$, so a 5 percent ratio bias corresponds to a 3.8 percent
burnup-scale shift. The reference value is tuned to this fault, $k = 0.0747$, half the mean $z$ shift 0.1493 of a
5 percent ratio bias (`monitoring/t6_2/results_T6_2.json`). At 1/day the TPR for a 5 percent ratio bias is 0.508
(1020 per day) and 0.798 (3800 per day); no cadence meets the 0.95 criterion for this fault either. The reason is the
one of {prf:ref}`cor-mon-small`: burnup spread within a pass dominates $d_p$ (counting noise is 0.5 to 29 percent of
the reference variance over passes 1 to 6), so $\delta$ per pebble is small.

The two statistics are complementary rather than competing. The Cs-137 rate against $s_\mathrm{meas}$ is the
statistic that carries information about a sensitivity step, at the price of inheriting the check-source error; the
ratio carries none about that fault but is the natural monitor for an error in the Cs-134 efficiency or the burnup
scale.

## In the code

```{list-table}
:header-rows: 1
:widths: 40 60

* - Theory
  - Code
* - standardised statistic $z_t$ of {prf:ref}`ex-mon-step`
  - `monitoring/t6_1/sim.py`, `Model.z(idx, s_true, s_meas, rng)`; reference $m_p, d_p$ in `Model.__init__`
    (`self.m`, `self.sd`); $\bar\delta(0.05)$ is `Model.dz5`, $k$ is `Model.k`
* - two-sided CUSUM {eq}`eq-mon-two-sided` with resets, in control
  - `monitoring/t6_1/sim.py`, `fpr_sim(M, h, k, T, L, S, rng)`; `cp`, `cm` are $C^+$, $C^-$
* - threshold selection on in-control streams
  - `monitoring/t6_1/sim.py`, `choose_h` (bisection on the grid `H_GRID`, target `TARGET_SEL = 0.08`)
* - TPR and delay after a step in the true sensitivity
  - `monitoring/t6_1/sim.py`, `tpr_sim`; confidence intervals `wilson`, `pois_ci`
* - ratio statistic {eq}`eq-mon-ratio` and the two faults
  - `monitoring/t6_2/sim.py`, `Model.ratio`, `Model.z` (clip `ZCLIP = 4.0`), `tpr_sim(..., fault, ...)` with
    `fault` in `"sensitivity"`, `"burnup_scale"`
* - audit of what the step moves
  - `monitoring/t6_2/audit_F5.py`, output `monitoring/t6_2/audit_F5.json`
* - Results
  - `results/T6.1.json`, `monitoring/t6_2/results_T6_2.json`
* - Acceptance tests
  - `tests/test_T6_1.py`, `tests/test_T6_2.py`
```

The code compares $C^\pm$ with $h$ using a strict inequality, as in {prf:ref}`alg-mon-cusum`, and works on the $z$
scale of {eq}`eq-mon-ck`; the log-likelihood scale of {eq}`eq-mon-cusum` is never formed explicitly.

## Exercises

1. Show that the CUSUM can be written as $S_t = \Lambda_t - \min_{0 \le j \le t} \Lambda_j$ with
   $\Lambda_t = \sum_{i \le t} l_i$ and $\Lambda_0 = 0$, and use this to draw the "V-mask" interpretation.
2. Prove Wald's identity $\mathbb{E}\big[\sum_{i \le N} l_i\big] = \mathbb{E}[l]\,\mathbb{E}[N]$ for a stopping time
   $N$ with $\mathbb{E}N < \infty$, and use it to show $\mathbb{E}_1[N_h] \ge h/I$.
3. For Poisson counts with mean $\lambda$ before and $(1 + \varepsilon)\lambda$ after a step, write $l(n)$ and show
   that the CUSUM is equivalent to {eq}`eq-mon-ck` with $z = n$ and
   $k = \lambda\varepsilon / \log(1 + \varepsilon)$. Compute $I$ and compare it with the Gaussian approximation
   $\lambda\varepsilon^2/2$.
4. In {prf:ref}`ex-mon-gauss`, the CUSUM is tuned to $\delta$ but the true shift is $\delta' < \delta/2$. Show that
   the post-change drift of $C_t$ is negative and that the CUSUM then detects only through fluctuations. Which
   entries of the T6.1 table are in this regime?
5. Using {eq}`eq-mon-gauss-delay`, estimate the number of pebbles needed to detect a 3 percent step with
   $\mathrm{ARL}_0 = 10^4$ pebbles for the T6.1 statistic ($c = 3.688$), and compare with the recorded 3 percent TPR
   at 1/day in `results/T6.1.json`.
6. Model the check-source error as a random offset $\eta \sim \mathcal{N}(0, (0.074)^2)$ on the mean of $z_t$,
   constant over an interval of $L$ pebbles. Ignoring the noise of $z_t$, find the smallest $h$ for which the
   probability of an in-control alarm within the interval is at most 0.08, and compare its growth in $L$ with the
   recorded thresholds 66.75 and 176.00.
7. Prove {prf:ref}`cor-mon-two-sided` in detail. For the symmetric Gaussian case $f_1^\pm = \mathcal{N}(\pm\delta, 1)$,
   explain why the two one-sided statistics are rarely positive at the same time, and what this suggests about the
   in-control run length of the two-sided scheme compared with $e^h/2$.

