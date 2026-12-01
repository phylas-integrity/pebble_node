# Gamma detection, counting statistics and peak estimation

{doc}`01_inventory` ended with the activities $A_i(B, t_\mathrm{cool})$ of the radiating nuclides in a pebble. This
chapter follows their photons to the detector and turns them into numbers. Three things happen on the way. Photons
are absorbed or scattered in matter, in the pebble itself and in whatever lies between pebble and crystal. The
detector converts each photon that interacts into a count in some energy bin, with a probability that depends on the
photon energy, the crystal and the electronics. And the counts are random. The first two steps are deterministic and
linear in the source, which gives the response operator $\mathbf{R}$; the third makes the spectrum a vector of
Poisson variables, which gives the likelihood. With both in hand we can state precisely what a net peak area is,
how uncertain it is, and how that uncertainty falls with the count time $t_c$.

Conventions for this chapter. $\mu(E)$ is a linear attenuation coefficient in cm$^{-1}$; the expected counts are
written $\boldsymbol{\mu} = \mathbb{E}[\mathbf{y}]$ as in {doc}`notation`, and the two uses of the letter are
distinguished by their argument. Energies are in keV.

## Photon attenuation

```{prf:definition} Linear attenuation coefficient
:label: def-det-mu

A photon of energy $E$ travelling through a homogeneous material interacts in a path element $\mathrm{d}x$ with
probability $\mu(E)\,\mathrm{d}x$, independently of the path already travelled. $\mu = \rho\,(\mu/\rho)$ is the
product of the density and the mass attenuation coefficient, the sum of the photoelectric, Compton (incoherent) and
pair-production contributions; coherent scattering deposits no energy and is left out in this repository.
```

```{prf:theorem} Beer-Lambert law
:label: thm-det-beer

The probability that a photon crosses a slab of thickness $x$ without interacting is

$$
T(x) = e^{-\mu x}.
$$ (eq-det-beer)
```

```{prf:proof}
Let $T(x)$ be the probability of no interaction in $[0, x]$. By the independence in {prf:ref}`def-det-mu`,
$T(x + \mathrm{d}x) = T(x)(1 - \mu\,\mathrm{d}x)$, so $T' = -\mu T$ with $T(0) = 1$.
```

{eq}`eq-det-beer` is a narrow-beam statement: a scattered photon counts as removed, which is correct for the
full-energy peak (a scattered photon has lost energy) but not for the continuum.

```{prf:example} Steel in the beam path
:label: ex-det-steel

The station design allows at most 15 mm of steel in the beam path (S1 in
`hardware_env/station/refs/SOURCES.md`). At 661.657 keV steel has $\mu = 0.56901$ cm$^{-1}$
(`hardware_env/station/materials.md`, NIST XCOM values for the station model), so
$T = e^{-0.56901 \times 1.5} = 0.426$.
```

A pebble attenuates its own radiation. The emitting atoms are spread through the volume, and each photon sees a
different path to the surface. The escape probability can be computed from chord lengths.

```{prf:lemma} Escape probability of a convex body
:label: lem-det-chord

Let $K$ be a convex body of volume $V$ and surface area $S$, filled with a material of attenuation coefficient
$\mu$, emitting uniformly in volume and isotropically in direction. Let $f(\ell)$ be the density of the length of a
chord drawn from the isotropic uniform family of lines that meet $K$, and $\bar\ell = \int \ell f(\ell)\,\mathrm{d}\ell$
its mean. Then the probability that an emitted photon leaves $K$ without interacting is

$$
P_\mathrm{esc} = \frac{1}{\mu \bar\ell} \int_0^\infty \big(1 - e^{-\mu\ell}\big)\, f(\ell)\,\mathrm{d}\ell,
\qquad \bar\ell = \frac{4V}{S}.
$$ (eq-det-escape-chord)
```

```{prf:proof}
(Sketch.) Parametrise an emission event (point $\mathbf{x}$, direction $\boldsymbol{\omega}$) by the oriented line
through $\mathbf{x}$ in direction $\boldsymbol{\omega}$ and the position $s \in [0, \ell]$ of $\mathbf{x}$ along its
chord. The uniform measure $\mathrm{d}\mathbf{x}\,\mathrm{d}\boldsymbol{\omega}$ factorises into the invariant
measure on lines times $\mathrm{d}s$, so a chord of length $\ell$ carries weight $\ell f(\ell)$. The photon born at
$s$ escapes with probability $e^{-\mu(\ell - s)}$, and $\int_0^\ell e^{-\mu(\ell - s)}\,\mathrm{d}s =
(1 - e^{-\mu\ell})/\mu$. Integrating this against $f(\ell)$ and dividing by the total weight
$\int \ell f(\ell)\,\mathrm{d}\ell = \bar\ell$ gives the first formula. The second is Cauchy's mean chord formula.
```

```{prf:theorem} Self-attenuation of a uniform sphere
:label: thm-det-sphere

For a sphere of radius $R$ and optical radius $\tau = \mu R$,

$$
P_\mathrm{esc}(\tau) = \frac{3}{8\tau^3}\Big[\,2\tau^2 - 1 + (1 + 2\tau)\,e^{-2\tau}\Big].
$$ (eq-det-sphere)

In particular $P_\mathrm{esc} = 1 - \tfrac34 \tau + O(\tau^2)$ as $\tau \to 0$ and $P_\mathrm{esc} \sim 3/(4\tau)$ as
$\tau \to \infty$.
```

```{prf:proof}
For isotropic uniform lines the foot of the perpendicular from the centre is uniform on the projected disk, so the
impact parameter $r$ has $r^2$ uniform on $[0, R^2]$. The chord length is $\ell = 2\sqrt{R^2 - r^2}$, hence $\ell^2$
is uniform on $[0, 4R^2]$ and $f(\ell) = \ell/(2R^2)$ on $[0, 2R]$, with $\bar\ell = 4R/3 = 4V/S$. Integration by
parts gives $\int_0^{2R} (1 - e^{-\mu\ell})\,\ell\,\mathrm{d}\ell = 2R^2 - \mu^{-2}\big[1 - (1 + 2\tau)e^{-2\tau}\big]$.
Inserting $f$ into {eq}`eq-det-escape-chord` means dividing this by $2R^2 \cdot \mu \cdot 4R/3$, and simplifying
gives {eq}`eq-det-sphere`. The expansion
$(1 + 2\tau)e^{-2\tau} = 1 - 2\tau^2 + \tfrac83\tau^3 - 2\tau^4 + O(\tau^5)$ gives the small-$\tau$ limit, and
the bracket is $2\tau^2(1 + o(1))$ for large $\tau$.
```

The small-$\tau$ form says that the mean distance from a uniformly distributed interior point to the surface,
averaged over directions, is $3R/4$. The same length $3R/4 = 2.25\,V/S$ is used in `measurement/response.py` as the
interior escape path of a scattered photon inside the crystal (U2 in `measurement/sources_T1_2.md`).

```{prf:example} A graphite pebble at 662 keV
:label: ex-det-pebble

Take the toy pebble radius $R = 3$ cm (`measurement/response.py`, `PEBBLE_RADIUS_CM`) and treat the sphere as
graphite with $\mu = 0.13491$ cm$^{-1}$ at 661.657 keV (`hardware_env/station/materials.md`, which also neglects
the uranium mass). Then $\tau = 0.405$ and {eq}`eq-det-sphere` gives $P_\mathrm{esc} = 0.752$; the first-order value
$1 - 3\tau/4 = 0.696$ is already poor. Because the sphere is invariant under rotations, the escape probability towards
one fixed direction is the same as the average over directions, so the number applies to a collimated detector
that sees the whole pebble.
```

```{prf:remark} What the generator assumes
:label: rem-det-noselfatt

The spectrum generator applies no self-attenuation (A3 in `measurement/sources_T1_3.md`). A common factor would be
absorbed by the solid angle, but $\mu$ falls with energy, so the omitted factor differs between lines and slightly
changes line ratios such as Cs-134 605 keV to Cs-137 662 keV.
```

## The detector as a linear operator

Fix a set of gamma lines $\ell = 1, \dots, L$ at energies $E_\ell$, each belonging to a nuclide $i(\ell)$ with
emission probability $I_\ell$ per decay, and an energy grid of $K$ bins.

```{prf:definition} Source vector, response matrix, efficiencies
:label: def-det-response

The *source vector* $\mathbf{a} \in \mathbb{R}^L_{\ge 0}$ has entries

$$
a_\ell = s\, m_\mathrm{HM}\, \Omega\, A_{i(\ell)}\, I_\ell ,
$$ (eq-det-source)

the rate of photons of line $\ell$ reaching the crystal face, where $A_{i}$ is the activity per gHM,
$m_\mathrm{HM}$ the heavy-metal mass, $\Omega$ the fraction of the $4\pi$ emission that reaches the detector and $s$
the detector sensitivity. The *response matrix* $\mathbf{R} \in \mathbb{R}^{K \times L}_{\ge 0}$ has entries
$R_{k\ell}$ = probability that a photon of line $\ell$ entering the face is recorded in bin $k$. Its column sums are
the *intrinsic total efficiency* $\varepsilon_\mathrm{tot}(E_\ell) = \sum_k R_{k\ell}$, and the part of column $\ell$
in the Gaussian photopeak sums to the *intrinsic peak efficiency* $\varepsilon_\mathrm{p}(E_\ell)$. The
*full-energy-peak efficiency* per emitted photon is $\varepsilon(E) = \Omega\,\varepsilon_\mathrm{p}(E)$.
```

```{prf:proposition} Linear forward model
:label: prop-det-linear

If the detector is live a fraction $\mathcal{L}$ of the count time and the ambient background has rate vector
$\mathbf{b}$, the expected spectrum is

$$
\boldsymbol{\mu} = \mathbb{E}[\mathbf{y}] = t_c\, \mathcal{L}\,\big(\mathbf{R}\,\mathbf{a} + \mathbf{b}\big).
$$ (eq-det-linear)

For fixed $\mathcal{L}$ the map $\mathbf{a} \mapsto \boldsymbol{\mu}$ is linear. The expected full-energy counts of
line $\ell$ are $t_c\,\mathcal{L}\, s\, m_\mathrm{HM}\, A_{i(\ell)}\, I_\ell\, \varepsilon(E_\ell)$.
```

```{prf:proof}
Photons of different lines and different emissions are recorded independently, so the expected count in bin $k$ is
the sum over lines of (photons arriving) times (probability of landing in $k$), plus background, all multiplied by
the live time $t_c\mathcal{L}$. The second statement sums the photopeak part of column $\ell$.
```

The shape of a column follows from the interaction physics {cite:p}`det:knoll2010`. A photon that is absorbed
photoelectrically deposits all of $E$; one that Compton scatters through angle $\theta$ leaves the scattered photon
with $E' = E/(1 + \alpha(1 - \cos\theta))$, $\alpha = E/m_e c^2$, and deposits $E - E'$ unless the scattered
photon is absorbed later. The deposit is largest at $\theta = \pi$, the Compton edge

$$
E_C = E\,\frac{2\alpha}{1 + 2\alpha}, \qquad E_\mathrm{bs} = E - E_C = \frac{E}{1 + 2\alpha},
$$ (eq-det-compton)

where $E_\mathrm{bs}$ is the energy of the backscattered photon. For 661.657 keV these are 477.3 keV and 184.3 keV
(`measurement/response_report.md`). The angular distribution, and hence the continuum shape, is given by the
Klein-Nishina cross section {cite:p}`det:kleinnishina1929`.

```{prf:remark} The repository's response columns
:label: rem-det-columns

`measurement/response.py` builds each column as a Gaussian photopeak plus a Klein-Nishina continuum up to
$E_C$ plus a backscatter bump, and scales it so the column sums to
$\varepsilon_\mathrm{tot}(E) = 1 - e^{-\mu_\mathrm{det}(E)\,x}$ ({eq}`eq-det-beer` along the crystal axis, $x$ the
crystal length minus dead layer). The probability $f_a(E)$ that a photon born inside the crystal is fully absorbed
solves the renewal equation
$f_a(E) = q(E)\big[f_\mathrm{pe} + f_\mathrm{pair} + f_\mathrm{c}\,\langle f_a(E - T)\rangle_\mathrm{KN}\big]$, with
$q = 1 - e^{-\mu\rho\,\ell_\mathrm{int}}$ and the branch fractions $f$ of the first interaction; it is solved on a
1 keV grid in increasing energy (`_fa_table`). At 661.657 keV the model gives $\varepsilon_\mathrm{tot} = 0.8745$ and
$\varepsilon_\mathrm{p} = 0.5867$ for a 3x3 in NaI(Tl), and $0.9055$ and $0.4764$ for a 44 percent coaxial HPGe
(`measurement/response_report.md`, `results/T1.2.json`). The backscatter weight is an unsourced placeholder, and the
model's peak-to-Compton ratio for HPGe at 1332.5 keV is 262.5 against cited values near 62 to 64, so the HPGe
continuum is about four times too weak (same report).
```

### Energy resolution

A full-energy event is not recorded at exactly $E$: the number of information carriers fluctuates and the
electronics add noise.

```{prf:proposition} Resolution model
:label: prop-det-fwhm

Suppose a deposit $E$ produces $n$ carriers with $\mathbb{E}[n] = E/w$ and $\operatorname{Var}(n) = F E / w$ (Fano
factor $F$, energy $w$ per carrier), the energy estimate is $w n$ plus independent noise of variance
$\sigma_e^2$, and the peak is Gaussian. Then

$$
\mathrm{FWHM}(E)^2 = W_e^2 + c^2 F w E, \qquad c = 2\sqrt{2\ln 2} \approx 2.355,
$$ (eq-det-fwhm)

with $W_e = c\,\sigma_e$.
```

```{prf:proof}
$\operatorname{Var}(wn + \text{noise}) = w^2 F E/w + \sigma_e^2 = F w E + \sigma_e^2$, and a Gaussian with standard
deviation $\sigma$ has full width at half maximum $c\,\sigma$.
```

In a semiconductor $F$ is small and $W_e$ matters; {eq}`eq-det-fwhm` is the form used for the HPGe. A scintillator
has few photoelectrons per keV and further broadening from light collection, and an empirical
$\mathrm{FWHM} = a + b\sqrt{E}$ is used for the NaI {cite:p}`det:knoll2010,det:gilmore2008`. The fitted constants are
$W_e^2 = 1.740$ keV$^2$, $c^2 F w = 0.003277$ keV for HPGe, fitted to four calibrated points of
{cite:t}`det:kim2023` with the two points bracketing 662 keV held out, and $a = -16.92$ keV,
$b = 2.471$ keV$^{1/2}$ for NaI (`results/T1.2.json`, keys `hpge.fit` and `nai.fit`). At 661.657 keV this gives
1.977 keV for HPGe and 46.64 keV (7.05 percent) for NaI, within 0.5 and 0.7 percent of the cited targets
(`measurement/response_report.md`). The factor of about 24 between the two decides what a peak estimator can do:
lines a few keV apart are separate in HPGe and merged in NaI.

```{figure} ../_static/img/fig_detector_response.png
:name: fig-det-response
:width: 100%
:alt: Detector response: total and full-energy-peak efficiency, resolution, response to one line

Response model of `measurement/response.py`: total and full-energy-peak intrinsic efficiency, energy resolution
against the cited points, and the response to a single 661.7 keV line (data from `measurement/response.npz` and
`results/T1.2.json`).
```

### Dead time

```{prf:proposition} Non-paralysable dead time
:label: prop-det-deadtime

If every recorded event makes the system blind for a fixed time $\tau$, and events arrive as a Poisson process of
rate $n$, the recorded rate $m$ and the live fraction $\mathcal{L}$ are

$$
m = \frac{n}{1 + n\tau}, \qquad \mathcal{L} = \frac{m}{n} = \frac{1}{1 + n\tau}.
$$ (eq-det-deadtime)
```

```{prf:proof}
In a long time $t$ the system is dead for $m t \tau$, so it is live for $t(1 - m\tau)$, during which it records
every arriving event: $m t = n t (1 - m\tau)$. Solve for $m$.
```

The repository uses $\tau = 22$ $\mu$s for NaI {cite:p}`det:chen1990` and $16$ $\mu$s for HPGe
{cite:p}`det:liu2021` (`measurement/response.py`, `TAU_US`), and in {eq}`eq-det-linear` it takes
$\mathcal{L} = 1/(1 + n\tau)$ with $n$ the total interaction rate including background (`gen_spectra.gen_spectra`).

## Poisson counting statistics

```{prf:definition} Poisson distribution
:label: def-det-poisson

A random variable $Y$ with values in $\mathbb{N}_0$ is Poisson with mean $\mu > 0$ if
$\mathbb{P}(Y = y) = e^{-\mu}\mu^y / y!$. Its probability generating function is
$G(z) = \mathbb{E}[z^Y] = e^{\mu(z - 1)}$.
```

```{prf:proposition} Mean equals variance
:label: prop-det-meanvar

If $Y \sim \mathrm{Poisson}(\mu)$ then $\mathbb{E}[Y] = \operatorname{Var}(Y) = \mu$.
```

```{prf:proof}
$G'(1) = \mu$ and $G''(1) = \mathbb{E}[Y(Y-1)] = \mu^2$, so $\operatorname{Var}(Y) = \mu^2 + \mu - \mu^2 = \mu$.
```

Why Poisson? The $N_0$ atoms of a nuclide decay independently, each within $t_c$ with probability
$p = 1 - e^{-\lambda t_c}$, so the number of decays is binomial; Le Cam's inequality bounds its total-variation
distance from $\mathrm{Poisson}(N_0 p)$ by $N_0 p^2$, which is negligible for $10^{10}$ or more atoms and
$p \ll 1$. The spectrum then follows by thinning.

```{prf:theorem} Poisson thinning
:label: thm-det-thinning

Let $D \sim \mathrm{Poisson}(\nu)$ and let each of the $D$ events, independently of the others and of $D$, be
assigned to bin $k \in \{1, \dots, K\}$ with probability $p_k$ or discarded with probability
$p_0 = 1 - \sum_k p_k$. Then the bin counts $y_1, \dots, y_K$ are independent with $y_k \sim \mathrm{Poisson}(\nu
p_k)$.
```

```{prf:proof}
Conditioning on $D$, the joint generating function is
$\mathbb{E}\big[\prod_k z_k^{y_k}\big] = \mathbb{E}\big[(p_0 + \sum_k p_k z_k)^D\big]
= \exp\big(\nu(\sum_k p_k z_k + p_0 - 1)\big) = \prod_k \exp\big(\nu p_k (z_k - 1)\big)$,
which is the product of the generating functions of independent $\mathrm{Poisson}(\nu p_k)$ variables.
```

```{prf:remark} Where the independence is only approximate
:label: rem-det-approx

Two effects break the exact statement. A decay can emit several photons in cascade, so one decay can contribute to
two bins; the covariance this induces is of order $\Omega^2$ per decay, negligible at the solid angles used here
($\Omega$ of order $10^{-9}$, below). Dead time is the larger effect: the recorded stream is no longer Poisson. For a
non-paralysable system the intervals between recorded events are $\tau$ plus an exponential with mean $1/n$, and the
renewal central limit theorem gives an index of dispersion of the total recorded count
$\operatorname{Var}(M)/\mathbb{E}[M] \to \mathcal{L}^2$. If each recorded event falls in bin $k$ with probability
$f_k$, independently of the timing, the law of total variance gives

$$
\frac{\operatorname{Var}(y_k)}{\mathbb{E}[y_k]} \to 1 - f_k\big(1 - \mathcal{L}^2\big).
$$ (eq-det-dispersion)

The generator draws Poisson counts with the dead-time-reduced mean, which is accurate when $f_k$ is small. In the
reference setup below, the 646 to 676 keV window holds $f = 0.027$ of the recorded events at
$\mathcal{L} = 0.760$, so the factor is 0.989.
```

With independent Poisson bins and the forward model {eq}`eq-det-linear`, the log-likelihood of parameters
$\boldsymbol{\theta}$ (burnup, cooling time, sensitivity, background) is

$$
\log p(\mathbf{y} \mid \boldsymbol{\theta}) = \sum_{k=1}^{K} \big[\,y_k \log \mu_k(\boldsymbol{\theta})
- \mu_k(\boldsymbol{\theta}) - \log y_k!\,\big],
$$ (eq-det-loglik)

the likelihood used by the inference of {doc}`03_inference`. Its Fisher information in the amplitudes of a linear
model $\boldsymbol{\mu} = \mathbf{T}\mathbf{a}$ is $I_{\ell m} = \sum_k T_{k\ell}T_{km}/\mu_k$. One consequence
bounds every peak estimator.

```{prf:theorem} Counting floor for a peak area
:label: thm-det-floor

Let $\mu_j = N g_j + \beta_j$ on a set of bins $W$, with peak shape $g_j \ge 0$, $\sum_{j \in W} g_j \le 1$, and known
background $\beta_j \ge 0$. Then the Fisher information of $N$ satisfies $I(N) \le 1/N$, and every unbiased
estimator $\hat N$ has

$$
\operatorname{Var}(\hat N) \ge N, \qquad \frac{\sqrt{\operatorname{Var}(\hat N)}}{N} \ge \frac{1}{\sqrt N}.
$$ (eq-det-floor)

Equality in $I(N) \le 1/N$ holds only if $\beta_j = 0$ wherever $g_j > 0$ and $\sum_j g_j = 1$. Unknown background
or other unknown amplitudes can only lower $I(N)$.
```

```{prf:proof}
$I(N) = \sum_j g_j^2/(N g_j + \beta_j) \le \sum_j g_j^2/(N g_j) = \sum_j g_j / N \le 1/N$, and the Cramer-Rao
inequality gives {eq}`eq-det-floor`. With nuisance amplitudes the bound is the inverse of the Schur complement of
the Fisher matrix, which is at most the diagonal entry $I(N)$.
```

```{prf:remark} A published rule of thumb
:label: rem-det-066

{cite:t}`det:nabielek2018` report a relative error of about $0.66/\sqrt{N_{137}}$ for the Cs-137 peak
(`measurement/refs/NABIELEK_2018_extract.md`). By {prf:ref}`thm-det-floor` no unbiased estimator does better than
$1/\sqrt{N}$ when $N$ is the expected peak count, so $N_{137}$ in that rule cannot be the plain expected count of
their Table 1; `measurement/diag_attribution.md` records the same observation and leaves it unresolved.
```

```{figure} ../_static/img/fig_spectrum.png
:name: fig-det-spectrum
:width: 100%
:alt: Simulated gamma spectrum of one pebble seen by NaI(Tl) and HPGe

A simulated spectrum of one pebble as seen by NaI(Tl) and HPGe, full range and the caesium region, with the lines
used by the peak estimators marked. In the zoom the HPGe resolves lines that the NaI merges.
```

## Net peak area

{numref}`fig-det-spectrum` shows the situation every peak estimator faces: the line of interest sits on a continuum
made by Compton scattering of higher-energy lines, with neighbours a few keV away.

```{prf:definition} Gross, background and net counts
:label: def-det-net

Let $W$ be a window of $n$ bins around the line and $S$ a set of side-band bins disjoint from $W$. The *gross count*
is $G = \sum_{j \in W} y_j$, a *background estimate* is a linear combination $\hat\beta = \sum_{i \in S} c_i y_i$
with fixed weights, and the *net count* is $\hat N = G - \hat\beta$.
```

```{prf:theorem} Mean and variance of the net count
:label: thm-det-netvar

Suppose that on $W \cup S$ the expected counts are $\mu_j = N g_j + \beta_j$, where the continuum is linear,
$\beta_j = \beta_0 + \beta_1 E_j$, the peak has no counts in $S$, and the weights reproduce linear functions:
$\sum_{i \in S} c_i(\beta_0 + \beta_1 E_i) = \sum_{j \in W}(\beta_0 + \beta_1 E_j)$ for all $\beta_0, \beta_1$. Then
with $N_W = N\sum_{j \in W} g_j$

$$
\mathbb{E}[\hat N] = N_W, \qquad
\operatorname{Var}(\hat N) = \sum_{j \in W} \mu_j + \sum_{i \in S} c_i^2\, \mu_i .
$$ (eq-det-netvar)
```

```{prf:proof}
By linearity, $\mathbb{E}[\hat N] = \sum_W (N g_j + \beta_j) - \sum_S c_i \beta_i = N_W$ because the two background
sums agree. The bins are independent Poisson variables ({prf:ref}`thm-det-thinning`), so the variance of the linear
combination is $\sum_W \operatorname{Var}(y_j) + \sum_S c_i^2 \operatorname{Var}(y_i)$, and
{prf:ref}`prop-det-meanvar` replaces each variance by its mean.
```

```{prf:corollary} Symmetric side bands on a flat continuum
:label: cor-det-flat

Let $m$ side-band bins lie on each side, placed symmetrically, and estimate the background by the straight line
through the two side-band means at their centroids. Then $c_i = n/(2m)$ for every $i \in S$, and on a flat
continuum of $\beta$ counts per bin

$$
\operatorname{Var}(\hat N) = N_W + n\beta\Big(1 + \frac{n}{2m}\Big).
$$ (eq-det-flat)
```

```{prf:proof}
The mean of a linear function over a band equals its value at the band centroid, so the straight line through the
two means reproduces linear functions and {prf:ref}`thm-det-netvar` applies. Evaluated at a window bin $j$ the line
gives weight $(x_R - j)/(x_R - x_L)$ to the left mean and $(j - x_L)/(x_R - x_L)$ to the right mean; summed over a
window symmetric between the centroids, each side receives total weight $n/2$, shared equally by its $m$ bins.
Substituting into {eq}`eq-det-netvar` with $\mu_i = \beta$ on $S$ gives
$\sum_W \mu_j + 2m (n/2m)^2\beta = N_W + n\beta + n^2\beta/(2m)$.
```

Wider side bands shrink the second term towards $n\beta$, the price being a stronger assumption that the continuum
is linear over a longer range. If an unrelated line falls in $W$ or $S$ the estimator is biased, and no amount of
counting removes it. This is the failure that drove the estimators of the repository: on the 256-bin grid (7.8125 keV
bins) I-132 at 667.7 keV and Nb-97 at 657.9 keV share bins with Cs-137 at 661.657 keV.

```{prf:remark} Detection and determination limits
:label: rem-det-currie

{cite:t}`det:currie1968` separates the decision whether a peak is present from the statement of how large a peak
must be to be detected reliably. Let $\sigma_0^2$ be the variance of $\hat N$ when $N = 0$; for
{prf:ref}`cor-det-flat`, $\sigma_0^2 = n\beta(1 + n/(2m))$. Declaring detection when $\hat N > L_C = k\sigma_0$
fixes the false-positive rate at $\alpha$ (normal approximation, $k = z_{1-\alpha}$). The detection limit $L_D$ is
the true $N$ detected with probability $1 - \alpha$: $L_D = L_C + k\sigma_D$ with $\sigma_D^2 = L_D + \sigma_0^2$,
whose solution is

$$
L_D = k^2 + 2k\sigma_0 ,
$$ (eq-det-currie)

that is $L_D = 2.71 + 3.29\,\sigma_0$ for $\alpha = 0.05$ ($k = 1.645$).
```

### Fitting estimators

When neighbouring peaks overlap, the net area is estimated by fitting templates. With a design matrix $\mathbf{D}$
whose columns are unit-area peak shapes and background shapes, ordinary least squares gives
$\hat{\mathbf{a}} = (\mathbf{D}^\top\mathbf{D})^{-1}\mathbf{D}^\top \mathbf{y}$. If the model is right it is unbiased
and, with $\boldsymbol{\Sigma} = \operatorname{diag}(\boldsymbol{\mu})$,
$\operatorname{Cov}(\hat{\mathbf{a}}) = (\mathbf{D}^\top\mathbf{D})^{-1}\mathbf{D}^\top\boldsymbol{\Sigma}\mathbf{D}
(\mathbf{D}^\top\mathbf{D})^{-1}$. The Poisson maximum-likelihood alternative maximises {eq}`eq-det-loglik` over
$\mathbf{a} \ge 0$ with $\boldsymbol{\mu} = \mathbf{T}\mathbf{a}$, and the classical algorithm is the multiplicative
update

$$
a_\ell \leftarrow a_\ell \sum_k T_{k\ell}\,\frac{y_k}{\mu_k}, \qquad \textstyle\sum_k T_{k\ell} = 1,
$$ (eq-det-em)

the expectation-maximisation algorithm for Poisson linear models {cite:p}`det:shepp1982`, known in image restoration
as the Richardson-Lucy iteration {cite:p}`det:richardson1972,det:lucy1974`. It keeps $\mathbf{a}$ non-negative and
does not decrease the likelihood.

```{prf:lemma} The update conserves counts
:label: lem-det-em-total

With unit column sums, one step of {eq}`eq-det-em` gives $\sum_\ell a_\ell^\mathrm{new} = \sum_k y_k$.
```

```{prf:proof}
$\sum_\ell a_\ell \sum_k T_{k\ell}\,y_k/\mu_k = \sum_k (y_k/\mu_k)\sum_\ell T_{k\ell}a_\ell = \sum_k y_k$.
```

## Relative uncertainty and count time

Rates, not counts, are fixed by the physics. Write $r_N$ for the expected net peak rate and $r_\beta$ for the
continuum rate per bin, both after dead time, so that $N_W = r_N t_c$ and $\beta = r_\beta t_c$.

```{prf:proposition} The $t_c^{-1/2}$ law
:label: prop-det-rsd

Under the assumptions of {prf:ref}`cor-det-flat`, the relative standard deviation of the net count is

$$
\mathrm{RSD}(t_c) = \frac{\sqrt{r_N + n r_\beta (1 + n/(2m))}}{r_N}\; t_c^{-1/2},
$$ (eq-det-rsd)

and the count time needed for a target $\rho$ is
$t_c = \big(r_N + n r_\beta(1 + n/(2m))\big)/(\rho^2 r_N^2)$.
```

```{prf:proof}
Divide the square root of {eq}`eq-det-flat` by $N_W = r_N t_c$.
```

Increasing the source strength, by opening the collimator or moving closer, raises $r_N$ but also the total rate, and
dead time caps what can be gained.

```{prf:proposition} Dead-time floor at fixed count time
:label: prop-det-deadtime-floor

Let the peak of interest receive a fraction $f_p$ of all interactions, total interaction rate $n$. Then the expected
peak count is $N = t_c f_p n/(1 + n\tau) < t_c f_p/\tau$, and by {prf:ref}`thm-det-floor` every unbiased estimator
has $\mathrm{RSD} > \sqrt{\tau/(f_p t_c)}$, however strong the source.
```

```{prf:proof}
{eq}`eq-det-deadtime` gives $N = t_c\,\mathcal{L}\,f_p\,n$; the bound follows from $n/(1 + n\tau) < 1/\tau$ and
{eq}`eq-det-floor`.
```

```{prf:example} The reference setup
:label: ex-det-reference

The repository's reference case follows {cite:t}`det:nabielek2018`: HPGe, 9.2 percent FIMA, 55 h cooling,
$t_c = 10$ s, and a collimated geometry $\Omega = 1.325 \times 10^{-9}$ chosen so that the recorded total rate is
15 kcps (`results/T1.3.json`, keys `setup_paper` and `geometry`). The expected Cs-137 photopeak count is 293.8 with
live fraction 0.760 (`part1_paper.primary_fwhm_model`, `table1_validation`), so the floor
{eq}`eq-det-floor` is $1/\sqrt{293.8} = 5.8$ percent. The fitted estimator achieves a standard deviation of 6.8
percent of the true count, and 7.8 percent of its own mean, which is biased low by 12.6 percent because the
generator has lines the four-peak design matrix does not know (same keys). The Cs-137 peak receives $f_p = 0.00196$
of the recorded events, so by {prf:ref}`prop-det-deadtime-floor` no geometry could push the 10 s relative error below
$\sqrt{16\ \mu\mathrm{s}/(0.00196 \times 10\ \mathrm{s})} = 2.9$ percent for this spectrum. The second setup of
{cite:t}`det:yan2013` (30 kcps incident, $t_c = 25$ s) gives 993.1 expected counts, a floor of 3.2 percent, and an
achieved 4.2 percent (`part2_paper`).
```

## In the code

```{list-table}
:header-rows: 1
:widths: 40 60

* - Concept
  - Implementation
* - Attenuation coefficients at 661.657 keV
  - `hardware_env/station/materials.md`, `hardware_env/station/xcom_table.json`; crystal XCOM tables in
    `measurement/data/xcom_NaI.csv`, `measurement/data/xcom_Ge.csv`
* - Response matrix $\mathbf{R}$, $\varepsilon_\mathrm{tot}$, $\varepsilon_\mathrm{p}$, Compton kernel
  - `measurement/response.py` (`response`, `line_row`, `intrinsic_eff_total`, `_fa_table`, `kn_dsdT`),
    `measurement/response.npz`, `results/T1.2.json`
* - Resolution {eq}`eq-det-fwhm` and the NaI law $a + b\sqrt{E}$
  - `measurement/response.py` (`fwhm`, `_hpge_fit`, `_nai_fit`); sources in `measurement/sources_T1_2.md`
* - Dead time {eq}`eq-det-deadtime`
  - `measurement/response.py` (`dead_time_measured`, `dead_time_true`, `TAU_US`)
* - Forward model {eq}`eq-det-linear` and Poisson draw
  - `measurement/gen_spectra.py` (`expected_rates`, `gen_spectra`, `gen_spectra_nb`, `line_table`, `bg_shape`)
* - Geometry $\Omega$ from a count-rate operating point
  - `measurement/gen_spectra.py` (`choose_omega`, `RATE_MEAS_CPS`); values in `results/T1.3.json` (`geometry`)
* - Side-band net area, {prf:ref}`thm-det-netvar`
  - `measurement/peaks.py` (`layout`, `net_peak`, `WIN_K`, `NSB`, `GAP`, `LINE_CUT`)
* - Least-squares and Poisson ML estimators
  - `measurement/peaks.py` (`paper_design`, `paper_ls`; `ml_templates`, `_em`, `ml_cs137`)
* - Reference-setup uncertainties
  - `results/T1.3.json` (`part1_paper`, `part2_paper`, `table1_validation`), `measurement/spectra_report.md`
```

The 256-bin side-band estimator (`peaks.net_peak`) is {prf:ref}`cor-det-flat` with one change: on the HPGe grid the
window is the single bin holding the line (the 2 keV peak is narrower than a 7.8125 keV bin), and the two side-band
bins on each side skip bins that hold a catalogued line with at least one photon per 100 decays, so the bands need
not be symmetric. The weights are still those of the straight line through the two side-band means, which reproduces
linear continua, so {eq}`eq-det-netvar` applies as stated.

## Exercises

1. Show from {eq}`eq-det-sphere` that $P_\mathrm{esc}(\tau)$ decreases in $\tau$, and evaluate it at $\tau = 0.405$
   to reproduce {prf:ref}`ex-det-pebble`. How large must $\tau$ be for the first-order formula to be off by more than
   10 percent?
2. For the HPGe side-band layout above ($n = 1$, $m = 2$ per side, symmetric) and a flat continuum, compare the
   variance of $\hat N$ with the floor of {prf:ref}`thm-det-floor` when $\beta = N_W$. What value of $m$ brings the
   background term within 10 percent of $n\beta$?
3. Interpret the HPGe fit $c^2 F w = 0.003277$ keV in {eq}`eq-det-fwhm` with $w = 2.96$ eV per electron-hole pair in
   germanium {cite:p}`det:knoll2010`. What Fano factor does it imply, and what does that suggest about the terms the
   model leaves out?
