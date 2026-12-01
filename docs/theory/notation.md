# Notation

Symbols used in more than one chapter. A chapter that needs a symbol with a different meaning says so where it is
introduced. Vectors and matrices are set in bold; $\mathbb{E}$, $\operatorname{Var}$ and $\operatorname{Cov}$ are
expectation, variance and covariance; $\mathcal{N}(\mu, \sigma^2)$ is the normal distribution and
$\mathrm{Poisson}(\mu)$ the Poisson distribution with mean $\mu$.

## Physics

```{list-table}
:header-rows: 1
:widths: 18 52 30

* - Symbol
  - Meaning
  - Unit
* - $B$
  - burnup: fission energy released per unit mass of initial heavy metal
  - GWd/tHM
* - $t$, $t_\mathrm{cool}$
  - time; cooling time since the pebble left the core
  - s, h or d (stated)
* - $N_i(t)$
  - number of atoms of nuclide $i$ (the inventory); $\mathbf{N} = (N_i)$
  - atoms (per pebble or per gHM, stated)
* - $\lambda_i$
  - decay constant of nuclide $i$; half-life $T_{1/2} = \ln 2 / \lambda_i$
  - s$^{-1}$
* - $A_i = \lambda_i N_i$
  - activity of nuclide $i$
  - Bq
* - $\gamma_i$
  - cumulative or independent fission yield of nuclide $i$ (stated)
  - per fission
* - $\phi$, $\sigma$
  - one-group neutron flux; one-group microscopic cross section
  - cm$^{-2}$ s$^{-1}$; cm$^2$
* - $E$
  - photon energy
  - keV or MeV
* - $I_{i\ell}$
  - emission probability of gamma line $\ell$ of nuclide $i$ per decay
  - 1
* - $\varepsilon(E)$
  - full-energy-peak efficiency at energy $E$ (detected full-energy counts per emitted photon)
  - 1
* - $\mathbf{R}$
  - detector response matrix; $R_{kj}$ is the probability that a photon emitted in source energy group $j$ is
    recorded in bin $k$
  - 1
* - $s$
  - detector sensitivity: multiplicative factor on the nominal response, $s = 1$ when nominal
  - 1
* - $t_c$
  - counting (live) time per measurement
  - s
* - $K$, $k$
  - number of spectrum bins; bin index
  -
* - $\mathbf{y} = (y_k)$
  - recorded spectrum, counts per bin
  - counts
* - $\boldsymbol{\mu} = (\mu_k)$
  - expected counts per bin, $\mathbb{E}[\mathbf{y}]$
  - counts
* - $\mathbf{b}$
  - expected background counts per bin
  - counts
```

## Inference and calibration

```{list-table}
:header-rows: 1
:widths: 18 82

* - Symbol
  - Meaning
* - $\boldsymbol{\theta}$
  - model or nuisance parameters of the forward model (cooling time, sensitivity, background, ...)
* - $\phi$
  - weights of an inference network (context distinguishes it from the flux)
* - $p(B \mid \mathbf{y})$
  - posterior of burnup given a spectrum; $q_\phi(B \mid \mathbf{y})$ its amortised approximation
* - $\hat{B}$, $\hat{\sigma}$
  - point estimate and predictive standard deviation of burnup
* - $S(q, B)$
  - scoring rule: loss of predictive distribution $q$ when the outcome is $B$ (for example the negative log
    likelihood $-\log q(B)$)
* - $\alpha$
  - miscoverage level; a $1 - \alpha$ interval should contain the truth with probability at least $1 - \alpha$
* - $r_i$
  - nonconformity score of calibration example $i$
* - $n$
  - number of calibration examples (in the calibration chapter)
* - $q_\alpha$
  - conformal quantile: the $\lceil (n + 1)(1 - \alpha) \rceil$-th smallest of $r_1, \dots, r_n$
* - $C_\alpha(\mathbf{y})$
  - conformal prediction set (interval) for $B$ given $\mathbf{y}$
```

## Multiple passes and monitoring

```{list-table}
:header-rows: 1
:widths: 18 82

* - Symbol
  - Meaning
* - $p$, $P$
  - pass index; number of passes of one pebble
* - $\rho$
  - correlation of measurement errors between two passes of the same pebble (equicorrelated model)
* - $\boldsymbol{\Sigma}$
  - covariance matrix of the per-pass errors
* - $x_t$
  - monitored quantity at time step $t$ (for example a standardised peak rate or ratio)
* - $\mu_0$, $\mu_1$
  - in-control and out-of-control mean of $x_t$
* - $k$
  - CUSUM reference value (allowance); context distinguishes it from the bin index
* - $S_t$
  - CUSUM statistic, $S_t = \max(0, S_{t-1} + x_t - k)$ with $S_0 = 0$ for an upward shift
* - $h$
  - CUSUM decision threshold: alarm at the first $t$ with $S_t > h$
* - $\mathrm{ARL}_0$, $\mathrm{ARL}_1$
  - average run length to alarm in control (false alarm) and after a shift (detection delay)
```

## Fixed-point arithmetic

```{list-table}
:header-rows: 1
:widths: 18 82

* - Symbol
  - Meaning
* - $Q(m, n)$
  - signed fixed-point format with $m$ integer bits (including the sign bit) and $n$ fractional bits, word length
    $W = m + n$; representable values are $k \cdot 2^{-n}$ for integers $-2^{W-1} \le k \le 2^{W-1} - 1$
* - $\Delta = 2^{-n}$
  - quantisation step (one unit in the last place)
* - $\mathrm{fl}(x)$
  - $x$ rounded to the format; with round-to-nearest, $\lvert \mathrm{fl}(x) - x \rvert \le \Delta / 2$ inside the
    range
* - `ap_fixed<W,I>`
  - the Vitis HLS / hls4ml type with total width $W$ and $I$ integer bits (sign included), that is $Q(I, W - I)$
```

```{note}
The hls4ml convention counts the sign bit among the integer bits, so `ap_fixed<12,4>` is $Q(4, 8)$: a range of
$[-8, 8 - 2^{-8}]$ with step $2^{-8}$. Some texts write $Q(m, n)$ with $m$ excluding the sign bit; this book does
not.
```
