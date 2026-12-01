# Theory

This part of the book develops the mathematics behind the measurement chain. Each chapter treats one stage: it
states the model, derives the results the code relies on, and closes with a section that points to the modules that
implement them. The chapters are written to be read in order, but each one states what it takes from earlier
chapters, so a reader interested in a single stage can start there.

## The problem

A fuel pebble leaves the core of a pebble-bed reactor and passes a gamma station. The quantity of interest is its
burnup $B$, the fission energy released per unit mass of initial heavy metal (GWd/tHM). Burnup is not observed
directly. What the station records is a gamma-ray spectrum: a vector of counts

$$
\mathbf{y} = (y_1, \dots, y_K) \in \mathbb{N}_0^{K},
$$

one count per energy bin, collected over a counting time $t_c$. The task is to infer $B$ from $\mathbf{y}$ with an
uncertainty statement that can be trusted, quickly enough to keep pace with the pebble flow, and on hardware that
computes in fixed-point arithmetic.

In Bayesian terms the target is the posterior

$$
p(B \mid \mathbf{y}) = \frac{p(\mathbf{y} \mid B)\, p(B)}{\int p(\mathbf{y} \mid B')\, p(B')\, \mathrm{d}B'},
$$

where $p(B)$ is the prior over burnup in the population of pebbles leaving the core and $p(\mathbf{y} \mid B)$ is
the likelihood implied by the physics. The likelihood has no convenient closed form: it is the end of a chain of
models, each with its own parameters and nuisance variables. The chain can, however, be simulated, and the rest of
the theory is about how to turn a simulator into a fast, calibrated posterior.

## The chain of models

Write the forward model as a composition of maps. With $\boldsymbol{\theta}$ collecting the nuisance parameters
(cooling time, detector sensitivity, background rate and so on),

$$
B \;\xrightarrow{\;\mathcal{D}\;}\; \mathbf{N}(B, t) \;\xrightarrow{\;\mathcal{A}\;}\; \mathbf{S}(E)
\;\xrightarrow{\;\mathcal{R}\;}\; \boldsymbol{\mu}(B, \boldsymbol{\theta})
\;\xrightarrow{\;\mathrm{Poisson}\;}\; \mathbf{y}.
$$

- $\mathcal{D}$ (depletion and decay) maps burnup and time to the nuclide inventory $\mathbf{N} = (N_i)$ by solving
  the Bateman equations with decay constants $\lambda_i$ and fission yields.
- $\mathcal{A}$ (activity to emission) maps the inventory to a photon source spectrum: line $\ell$ of nuclide $i$
  is emitted at rate $\lambda_i N_i I_{i\ell}$, with $I_{i\ell}$ its emission probability per decay.
- $\mathcal{R}$ (detector response) maps the source spectrum to the expected counts per bin,
  $\boldsymbol{\mu} = t_c\, s\, \mathbf{R}\,\mathbf{S} + \mathbf{b}$, through the response matrix $\mathbf{R}$ (which
  carries the full-energy efficiency $\varepsilon(E)$, resolution and Compton continuum), a sensitivity factor $s$ and
  a background $\mathbf{b}$.
- Counting is Poisson: $y_k \sim \mathrm{Poisson}(\mu_k)$ independently across bins.

The inverse direction is where the statistics lives:

- An amortised inference network $q_\phi(B \mid \mathbf{y})$ is trained on simulated pairs $(B, \mathbf{y})$ so
  that one forward pass approximates the posterior for any new spectrum.
- Split conformal calibration turns the network's output into intervals with a finite-sample coverage guarantee
  under exchangeability, and the shift analysis asks what happens when exchangeability fails.
- Pebbles recirculate, so the same pebble is measured several times; a sequential update combines the per-pass
  posteriors, allowing for errors that are correlated between passes.
- The network is deployed in fixed-point arithmetic of format $Q(m, n)$; quantisation and stored-bit faults perturb
  its output, and the perturbation can be bounded.
- The station itself can drift. A CUSUM statistic $S_t$ on the measurement stream raises an alarm when it crosses a
  threshold $h$.
- Finally, the inference, calibration and fixed-point machinery is reused unchanged for a second domain, seismic
  building damage, which tests how much of it depends on the physics of the first.

## How the chapters depend on each other

```{list-table}
:header-rows: 1
:widths: 30 30 40

* - Chapter
  - Builds on
  - Supplies
* - {doc}`01_inventory`
  - none
  - inventory $\mathbf{N}(B, t)$ and line activities
* - {doc}`02_detector`
  - 1
  - likelihood $p(\mathbf{y} \mid B, \boldsymbol{\theta})$, peak estimators and their variances
* - {doc}`03_inference`
  - 2
  - amortised posterior $q_\phi(B \mid \mathbf{y})$, scoring rules
* - {doc}`04_multipass`
  - 3
  - combined posterior over passes with between-pass correlation $\rho$
* - {doc}`05_calibration`
  - 3
  - conformal quantile $q_\alpha$, coverage under shift
* - {doc}`06_fixed_point`
  - 3, 5
  - error bounds for $Q(m, n)$ arithmetic and bit flips
* - {doc}`07_monitoring`
  - 2
  - CUSUM statistic $S_t$, threshold $h$, run lengths
* - {doc}`08_seismic`
  - 3, 5, 6
  - transfer of the inference and calibration machinery
```

## Reading guide

- **For the physics:** chapters 1 and 2 are self-contained and need only basic radioactive decay and Poisson
  statistics.
- **For the statistics:** chapter 3 sets up the inference problem; chapters 4 and 5 can then be read in either
  order.
- **For deployment:** chapter 6 needs the network of chapter 3 and the coverage notion of chapter 5; chapter 7 needs
  only the counting model of chapter 2.
- **For the second domain:** chapter 8 assumes chapters 3, 5 and 6.

Symbols shared between chapters are listed in {doc}`notation`. Equations are numbered by chapter, so (3.2) is the
second numbered equation of chapter 3. Definitions, theorems and algorithms are numbered in the same way and can be
followed by their links. Each chapter ends with its references and with an "In the code" section that names the
modules implementing it.
