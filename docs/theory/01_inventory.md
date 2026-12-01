# Fission-product inventory and burnup

A pebble's burnup cannot be weighed or counted directly. What leaves the pebble and reaches a detector is gamma
radiation from the fission products and activation products that the irradiation has left behind. Before anything
can be inferred from a spectrum we therefore need the forward map from burnup, and from the irradiation history that
produced it, to the inventory of radiating nuclides. This chapter builds that map, the operator $\mathcal{D}$ of
{doc}`index`: it defines burnup, derives the Bateman equations and their solutions, shows why some activities track
burnup and others track the recent power, and ends with the two modules that implement the result.

Conventions for this chapter. Inventories are counted per gram of initial heavy metal (gHM), as in the code.
$Y_i$ denotes a fission yield (written $\gamma_i$ in {doc}`notation`); $\mathbf{A}$ in bold is the Bateman matrix and
$A_i = \lambda_i N_i$ in italic is the activity of nuclide $i$. Time is in seconds unless a unit is stated.

## Burnup

Two measures of burnup are in use. One counts fissions, the other counts energy.

```{prf:definition} Fissions per initial heavy-metal atom
:label: def-inv-fima

Let $H_0$ be the number of heavy-metal atoms (uranium and heavier) in the fresh fuel and $N_f(t)$ the number of
fissions that have occurred up to time $t$. The burnup in FIMA is

$$
\mathrm{FIMA}(t) = \frac{N_f(t)}{H_0},
$$ (eq-inv-fima)

usually quoted in percent.
```

```{prf:definition} Specific burnup
:label: def-inv-burnup

Let $E(t)$ be the recoverable fission energy released up to time $t$ and $m_\mathrm{HM}$ the initial heavy-metal
mass. The specific burnup is $B(t) = E(t) / m_\mathrm{HM}$, quoted in GWd/tHM. Since

$$
1\ \mathrm{GWd/tHM} = \frac{10^9\ \mathrm{W} \times 86400\ \mathrm{s}}{10^6\ \mathrm{g}}
= 8.64 \times 10^{7}\ \mathrm{J\,g^{-1}},
$$ (eq-inv-gwd-unit)

a burnup in J/g is converted to GWd/tHM by dividing by $8.64 \times 10^7$.
```

```{prf:proposition} Conversion between FIMA and GWd/tHM
:label: prop-inv-conversion

Suppose every fission releases the same recoverable energy $Q$ (in J) and the fresh heavy metal has mean molar mass
$\bar M$ (in g/mol). Then

$$
B\,[\mathrm{GWd/tHM}] = \mathrm{FIMA} \cdot \frac{N_A\, Q}{\bar M \cdot 8.64 \times 10^{7}\ \mathrm{J\,g^{-1}}},
$$ (eq-inv-fima-gwd)

with $N_A$ the Avogadro constant. For uranium with U-235 mass fraction $w$,

$$
\frac{1}{\bar M} = \frac{w}{M_{235}} + \frac{1 - w}{M_{238}}.
$$ (eq-inv-mbar)
```

```{prf:proof}
The energy released is $E = Q N_f$ and the initial mass is $m_\mathrm{HM} = H_0 \bar M / N_A$. Dividing,
$E / m_\mathrm{HM} = (N_f / H_0) \, N_A Q / \bar M$ in J/g, and {eq}`eq-inv-gwd-unit` converts to GWd/tHM. For
{eq}`eq-inv-mbar`, one gram of heavy metal contains $w / M_{235} + (1 - w)/M_{238}$ moles, which is $1/\bar M$ by
definition of the mean molar mass.
```

```{prf:example} The repository's conversion factor
:label: ex-inv-conversion

The code uses $w = 0.086$ and $M_{235} = 235.0439$, $M_{238} = 238.0508$ g/mol (`measurement/inventory.py`,
`ENRICH`; enrichment cited as S2 in `measurement/sources.md`), so $\bar M = 237.79$ g/mol. The energy per fission is
the U-235 value of ENDF/B-VIII.0 {cite:p}`inv:brown2018` with the neutrino energy excluded, $Q = 194.08$ MeV
(`results/T1.1.json`, key `model.Q_MeV`). Equation {eq}`eq-inv-fima-gwd` gives 9.114 GWd/tHM per percent FIMA, and
the final burnup of 9.2 percent FIMA used as a reference by {cite:t}`det:nabielek2018` becomes 83.85 GWd/tHM
(`results/T1.3.json`, key `fima`). The common round value of about 200 MeV per fission {cite:p}`inv:lamarsh2001`
would give about 9.4 GWd/tHM per percent FIMA instead.
```

```{prf:remark} $Q$ is not constant
:label: rem-inv-q

Plutonium fissions release more energy: 198.58 MeV for Pu-239 and 201.98 MeV for Pu-241 in the same data
(`results/T1.1.json`, `model.Q_MeV`). The Pu-239 share of fissions in the model grows from 0 in fresh fuel to 0.316 at
50 GWd/tHM and 0.503 at 90 GWd/tHM (`logs/T1.1/model_info.json`, `pu239_fission_fraction_at_discharge`). The
fixed-$Q$ conversion is therefore an approximation: the depletion model's own FIMA at 90 GWd/tHM is 9.785 percent
(`results/T1.1.json`, `validation_inet_formula.B90.fima_model`), against $90 / 9.114 = 9.875$ percent from
{eq}`eq-inv-fima-gwd` with the U-235 value.
```

Burnup is also a clock. At constant specific power $P$ (W per gHM),

$$
B(t) = \frac{P\, t}{8.64 \times 10^7}, \qquad F = \frac{P}{\sum_f x_f Q_f},
$$ (eq-inv-b-of-t)

where $F$ is the fission rate per gHM and $x_f$ the fraction of fissions in fissile nuclide $f$. The repository takes
$P = 250\ \mathrm{MW} / (420000 \times 6.95\ \mathrm{g}) = 85.65$ W/gHM (`measurement/inventory.py`, `P_SPEC`,
from S1 and S2 in `measurement/sources.md`), so reaching 90 GWd/tHM takes 1050.8 days
(`logs/T1.1/model_info.json`, `irradiation_days_at_90`). The time scale matters below: it is long compared with
the half-lives of most gamma emitters and short compared with that of Cs-137.

## The Bateman equations

Consider $n$ nuclides with atom numbers $\mathbf{N}(t) = (N_1, \dots, N_n)$ in a neutron flux $\phi$. Nuclide $j$
decays with constant $\lambda_j$, a fraction $b_{j \to i}$ of its decays producing nuclide $i$; it captures neutrons
at rate $\sigma_{c,j}\phi$ per atom and is removed by absorption at rate $\sigma_{a,j}\phi$; and fission produces it
directly at rate $F Y_j$.

```{prf:definition} Depletion system
:label: def-inv-bateman

The Bateman system {cite:p}`inv:bateman1910` with neutron reactions is

$$
\frac{\mathrm{d}\mathbf{N}}{\mathrm{d}t} = \mathbf{A}\,\mathbf{N} + F\,\mathbf{Y},
\qquad
A_{ii} = -(\lambda_i + \sigma_{a,i}\phi), \quad
A_{ij} = b_{j \to i}\lambda_j + \sigma_{c, j \to i}\,\phi \ \ (i \ne j),
$$ (eq-inv-bateman)

with $\mathbf{Y} = (Y_1, \dots, Y_n)$ the independent fission yields and $\sigma_{c, j\to i}$ the capture cross
section of $j$ that leads to $i$. Without neutron terms it reduces to the decay equations of Bateman.
```

When $\phi$ and $F$ are constant, {eq}`eq-inv-bateman` is a linear system with constant coefficients and is solved
by the matrix exponential.

```{prf:theorem} Solution by the matrix exponential
:label: thm-inv-expm

Let $\mathbf{A}$ and $\mathbf{S} = F\mathbf{Y}$ be constant and $\mathbf{N}(0) = \mathbf{N}_0$. Then

$$
\mathbf{N}(t) = e^{\mathbf{A}t}\,\mathbf{N}_0 + \int_0^t e^{\mathbf{A}(t-u)}\,\mathbf{S}\,\mathrm{d}u .
$$ (eq-inv-duhamel)

If $\mathbf{A}$ is invertible, the integral equals $\mathbf{A}^{-1}(e^{\mathbf{A}t} - \mathbf{I})\,\mathbf{S}$. Without
sources, $\mathbf{N}(t) = e^{\mathbf{A}t}\mathbf{N}_0$.
```

```{prf:proof}
Since $\frac{\mathrm{d}}{\mathrm{d}t} e^{-\mathbf{A}t} = -\mathbf{A}e^{-\mathbf{A}t}$ and $\mathbf{A}$ commutes with
its exponential,
$\frac{\mathrm{d}}{\mathrm{d}t}\big(e^{-\mathbf{A}t}\mathbf{N}\big) = e^{-\mathbf{A}t}(\mathbf{N}' - \mathbf{A}\mathbf{N})
= e^{-\mathbf{A}t}\mathbf{S}$. Integrating from 0 to $t$ and multiplying by $e^{\mathbf{A}t}$ gives
{eq}`eq-inv-duhamel`. For the closed form, $\frac{\mathrm{d}}{\mathrm{d}u}\big(-\mathbf{A}^{-1}e^{\mathbf{A}(t-u)}\big)
= e^{\mathbf{A}(t-u)}$, so the integral is $\mathbf{A}^{-1}(e^{\mathbf{A}t} - \mathbf{I})$ applied to $\mathbf{S}$.
```

The closed form needs $\mathbf{A}^{-1}$, which fails when a nuclide is stable ($A_{ii} = 0$). A standard device avoids
the inverse altogether.

```{prf:lemma} Augmented matrix
:label: lem-inv-augmented

Let $\mathbf{M} = \begin{pmatrix} \mathbf{A} & \mathbf{S} \\ \mathbf{0}^\top & 0 \end{pmatrix}$, of size
$(n+1) \times (n+1)$. Then

$$
e^{\mathbf{M}t} = \begin{pmatrix} e^{\mathbf{A}t} & \int_0^t e^{\mathbf{A}u}\,\mathrm{d}u\;\mathbf{S} \\
\mathbf{0}^\top & 1 \end{pmatrix},
$$ (eq-inv-augmented)

so the first $n$ entries of the last column of $e^{\mathbf{M}t}$ are the solution of {eq}`eq-inv-bateman` with
$\mathbf{N}_0 = \mathbf{0}$.
```

```{prf:proof}
By induction, $\mathbf{M}^k = \begin{pmatrix} \mathbf{A}^k & \mathbf{A}^{k-1}\mathbf{S} \\ \mathbf{0}^\top & 0
\end{pmatrix}$ for $k \ge 1$. Summing the exponential series, the upper right block is
$\sum_{k \ge 1} \frac{t^k}{k!}\mathbf{A}^{k-1}\mathbf{S} = \int_0^t e^{\mathbf{A}u}\,\mathrm{d}u\,\mathbf{S}$, which
after the substitution $u \mapsto t - u$ is the integral in {eq}`eq-inv-duhamel`.
```

How to compute $e^{\mathbf{A}t}$ reliably is a subject in its own right {cite:p}`inv:moler2003`; the chains used here
have at most four members, and the code calls a library routine. For a pure decay chain the exponential is known in
closed form.

```{prf:theorem} Bateman solution of a linear chain
:label: thm-inv-bateman-chain

Consider the chain $1 \to 2 \to \cdots \to n$ with branching ratios $b_i = b_{i \to i+1}$, distinct decay
constants $\lambda_1, \dots, \lambda_n$, $N_1(0) = N_0$ and $N_i(0) = 0$ for $i > 1$, and no sources. Then

$$
N_n(t) = N_0 \Big(\prod_{i=1}^{n-1} b_i \lambda_i\Big) \sum_{j=1}^{n}
\frac{e^{-\lambda_j t}}{\prod_{k \ne j} (\lambda_k - \lambda_j)} .
$$ (eq-inv-bateman-explicit)
```

```{prf:proof}
Take Laplace transforms, $\tilde N_i(z) = \int_0^\infty e^{-zt} N_i(t)\,\mathrm{d}t$. The first equation
$N_1' = -\lambda_1 N_1$ gives $z\tilde N_1 - N_0 = -\lambda_1 \tilde N_1$, so $\tilde N_1 = N_0/(z + \lambda_1)$. For
$i \ge 2$, $N_i' = b_{i-1}\lambda_{i-1}N_{i-1} - \lambda_i N_i$ with $N_i(0) = 0$ gives
$\tilde N_i = b_{i-1}\lambda_{i-1}\tilde N_{i-1}/(z + \lambda_i)$. Hence

$$
\tilde N_n(z) = N_0 \Big(\prod_{i=1}^{n-1} b_i\lambda_i\Big) \prod_{j=1}^{n} \frac{1}{z + \lambda_j}.
$$

The poles $-\lambda_j$ are simple because the $\lambda_j$ are distinct, and the partial fraction expansion is
$\prod_j (z + \lambda_j)^{-1} = \sum_j c_j/(z + \lambda_j)$ with $c_j = \prod_{k \ne j}(\lambda_k - \lambda_j)^{-1}$
(multiply by $z + \lambda_j$ and set $z = -\lambda_j$). Inverting term by term, $1/(z + \lambda_j)$ is the transform
of $e^{-\lambda_j t}$, which gives {eq}`eq-inv-bateman-explicit`.
```

```{prf:remark} Coincident decay constants
:label: rem-inv-degenerate

If two decay constants coincide, {eq}`eq-inv-bateman-explicit` has a removable singularity; the limit produces terms
$t e^{-\lambda t}$ and the chain matrix is no longer diagonalisable. A branched network is handled by superposition:
the solution is linear in the initial data and sources, so the contributions of all paths from a parent to a
daughter add.
```

```{prf:example} Zr-95, Nb-95m and Nb-95
:label: ex-inv-zr95

Zr-95 (half-life 64.03 d) decays to Nb-95m with branching 0.0108 and to Nb-95 with branching 0.9892; Nb-95m (3.61 d)
decays to Nb-95 (34.99 d) by isomeric transition with branching 0.944 (`measurement/data/decay_consts.json`, from
ENDF/B-VIII.0). The Nb-95 inventory after discharge is the sum of four terms: its own decay, the direct path from
Zr-95 ({eq}`eq-inv-bateman-explicit` with $n = 2$), the path from Nb-95m ($n = 2$) and the path
Zr-95 $\to$ Nb-95m $\to$ Nb-95 ($n = 3$). These are exactly the four terms of `inventory.activity` for `'Nb95'`.
```

### Independent and cumulative yields

Fission fragments are neutron rich and decay through short beta chains. Evaluated data give two yields.

```{prf:definition} Independent and cumulative fission yields
:label: def-inv-yields

The *independent yield* $Y^\mathrm{I}_i$ is the number of atoms of nuclide $i$ formed directly per fission, after
prompt neutron emission. The *cumulative yield* $Y^\mathrm{C}_i$ is the total number of atoms of $i$ produced per
fission once all precursors have decayed:

$$
Y^\mathrm{C}_i = Y^\mathrm{I}_i + \sum_{j} b_{j \to i}\, Y^\mathrm{C}_j .
$$ (eq-inv-cumulative)

In ENDF-6 files they are sections MF8 MT454 and MT459 {cite:p}`inv:brown2018`.
```

Using the cumulative yield as the source of a nuclide treats its precursors as decaying instantly. The next result
bounds the error of that shortcut.

```{prf:proposition} Prompt-precursor approximation
:label: prop-inv-prompt

Let precursor $p$ feed nuclide $d$ with branching $b$, with constant fission rate $F$, both starting at zero. Let
$N_d$ solve the exact two-member system and $\hat N_d$ solve
$\hat N_d' = F(Y^\mathrm{I}_d + b\,Y^\mathrm{C}_p) - \lambda_d \hat N_d$, where $Y^\mathrm{C}_p = Y^\mathrm{I}_p$ is
the cumulative yield of the precursor if it has no precursors of its own. Then for all $t \ge 0$

$$
0 \le \hat N_d(t) - N_d(t) \le \frac{b\,F\,Y^\mathrm{I}_p}{\lambda_p}.
$$ (eq-inv-prompt-bound)
```

```{prf:proof}
The precursor obeys $N_p' = F Y^\mathrm{I}_p - \lambda_p N_p$, so $\lambda_p N_p(t) = F Y^\mathrm{I}_p (1 -
e^{-\lambda_p t})$. The difference $e = \hat N_d - N_d$ then satisfies
$e' = b F Y^\mathrm{I}_p e^{-\lambda_p t} - \lambda_d e$, $e(0) = 0$, whose solution
$e(t) = bFY^\mathrm{I}_p \int_0^t e^{-\lambda_p u} e^{-\lambda_d (t-u)}\,\mathrm{d}u$ is non-negative and at most
$bFY^\mathrm{I}_p \int_0^\infty e^{-\lambda_p u}\,\mathrm{d}u$.
```

The bound is the equilibrium inventory of the precursor itself. Relative to $N_d \approx F Y^\mathrm{C}_d t$ it is
of order $1/(\lambda_p t)$, negligible for a precursor living minutes or hours in a pebble irradiated for about three
years. The approximation fails for a precursor that lives longer than its daughter, and those chains must be kept
explicitly (Te-132 $\to$ I-132 is the standard example).

## Irradiation history and cooling

The central fact of this section is that different nuclides remember different parts of the irradiation.

```{prf:theorem} Activity at the end of a constant irradiation
:label: thm-inv-saturation

Let nuclide $i$ be produced at the constant rate $F Y_i$ for a time $T$, with no capture and $N_i(0) = 0$. Then its
activity at the end of irradiation and after a further cooling time $t_\mathrm{cool}$ is

$$
A_i(T) = Y_i F \big(1 - e^{-\lambda_i T}\big), \qquad
A_i(T + t_\mathrm{cool}) = Y_i F \big(1 - e^{-\lambda_i T}\big)\, e^{-\lambda_i t_\mathrm{cool}} .
$$ (eq-inv-sat)
```

```{prf:proof}
{eq}`eq-inv-duhamel` in one dimension with $A = -\lambda_i$ gives $N_i(T) = F Y_i (1 - e^{-\lambda_i T})/\lambda_i$.
Multiply by $\lambda_i$. After discharge the source is zero and $N_i$ decays as $e^{-\lambda_i t_\mathrm{cool}}$.
```

```{prf:corollary} Saturation and linear regimes
:label: cor-inv-limits

Write $x = \lambda_i T$. Since $x - x^2/2 \le 1 - e^{-x} \le x$ for $x \ge 0$:

1. If $x \gg 1$, $A_i(T) \to Y_i F$: the activity is *saturated*. It depends on the fission rate at the end of
   irradiation and not on how long the fuel was irradiated.
2. If $x \ll 1$, $A_i(T) = \lambda_i Y_i F T\,(1 - x/2 + O(x^2)) = \lambda_i Y_i N_f(T)\,(1 + O(x))$: the activity
   is proportional to the total number of fissions, hence to burnup.
```

```{prf:example} Cs-137 is nearly, but not exactly, linear
:label: ex-inv-cs137-sat

Cs-137 has $\lambda = 7.302 \times 10^{-10}$ s$^{-1}$ (`measurement/data/decay_consts.json`, a half-life of 30.08 a).
For the 1050.8-day irradiation to 90 GWd/tHM, $x = 0.0663$ and $(1 - e^{-x})/x = 0.9676$: the activity is 3.2
percent below proportionality. Nb-95m, at the other extreme, has $x \approx 200$ and is saturated.
```

Constant power is a modelling choice; a pebble in a multi-pass core sees a sequence of power levels separated by
periods outside the core. The general statement follows from the same argument.

```{prf:theorem} Activity under an arbitrary history
:label: thm-inv-history

Let the fission rate be $F(u)$ for $0 \le u \le T$, with the other assumptions of {prf:ref}`thm-inv-saturation`. Then

$$
A_i(T) = \lambda_i Y_i \int_0^T F(u)\, e^{-\lambda_i (T - u)}\,\mathrm{d}u .
$$ (eq-inv-history)
```

```{prf:proof}
Variation of constants as in {prf:ref}`thm-inv-expm`, with the time-dependent source $F(u)Y_i$, gives
$N_i(T) = Y_i\int_0^T F(u)e^{-\lambda_i(T-u)}\,\mathrm{d}u$.
```

The activity is a weighted integral of the fission history with an exponential memory of length $1/\lambda_i$. For
Cs-137 the kernel is close to 1 over the whole irradiation, so $A_{137} \approx \lambda_{137} Y_{137} N_f(T)$
whatever the history. For a nuclide with a half-life of days the kernel sees only the last few days.

```{prf:corollary} Short-lived to Cs-137 ratios measure recent power
:label: cor-inv-ratio

Take a saturated nuclide $s$ and Cs-137 in the linear regime under constant power. Then

$$
\frac{A_s}{A_{137}} \approx \frac{Y_s}{Y_{137}}\,\frac{1}{\lambda_{137} T}\,
e^{-(\lambda_s - \lambda_{137}) t_\mathrm{cool}}
= \frac{Y_s}{Y_{137}}\,\frac{P}{8.64 \times 10^{7}\,\lambda_{137} B}\,
e^{-(\lambda_s - \lambda_{137}) t_\mathrm{cool}},
$$ (eq-inv-ratio)

using {eq}`eq-inv-b-of-t`. At fixed burnup the ratio is proportional to the specific power; under a variable history
$P$ is replaced by the power averaged with the kernel of {eq}`eq-inv-history`, that is, the power of the last few
half-lives of $s$ before discharge.
```

```{prf:proof}
Divide {eq}`eq-inv-sat` for $s$ (with $1 - e^{-\lambda_s T} \approx 1$) by the linear-regime form
$A_{137} \approx Y_{137} F \lambda_{137} T$, and substitute $T = 8.64 \times 10^7 B / P$.
```

```{prf:example} A last pass at reduced power
:label: ex-inv-last-pass

If a pebble's last pass lasts $T_L$ at a fission rate $rF$, and the time out of core before it is long compared with
$1/\lambda_s$, then {eq}`eq-inv-history` gives $A_s \approx Y_s\,rF\,(1 - 2^{-T_L/T_{1/2,s}})$ while Cs-137 is
unchanged to first order. The repository's diagnostic D1 fits exactly this factor $r(1 - 2^{-T_L/T_{1/2}})$ to the
short-lived to Cs-137 count ratios of the reference spectrum of {cite:t}`det:nabielek2018` (their Table 1), with parent half-lives
16.75 h (Zr-97 for Nb-97), 33.04 h (Ce-143) and 76.90 h (Te-132 for I-132). The best fit is $T_L = 47.5$ h,
$r = 0.529$ (`measurement/r3_2/ablations.json`, key `D1_diagnostic_last_pass_not_applied`). It is a diagnostic only
and is not applied to the inventory.
```

## Burnup indicators

```{prf:definition} Burnup indicator
:label: def-inv-indicator

A burnup indicator is a function of measurable activities that is monotone in $B$ and, to the accuracy required,
independent of the irradiation history and of the absolute detection efficiency.
```

```{prf:proposition} Cs-137 activity is nearly linear in burnup
:label: prop-inv-cs137

With constant fission rate, no capture on Cs-137 and $H_0$ initial heavy-metal atoms,

$$
\frac{A_{137}(T)}{\lambda_{137}\, Y_{137}\, H_0} = \mathrm{FIMA}(T)\;\frac{1 - e^{-\lambda_{137}T}}{\lambda_{137}T}.
$$ (eq-inv-cs137)
```

```{prf:proof}
{eq}`eq-inv-sat` with $N_f(T) = FT = H_0\,\mathrm{FIMA}(T)$.
```

The left side of {eq}`eq-inv-cs137` is the form of the Cs-137 burnup formula used at HTR-10 (quoted in
`measurement/sources.md`, "Validation against published relations"). Applied to the model's Cs-137 activity it
returns 0.976, 0.972 and 0.967 of the model's true FIMA at 10, 50 and 90 GWd/tHM (`results/T1.1.json`,
`validation_inet_formula`); the drift is of the size of the saturation factor of {prf:ref}`ex-inv-cs137-sat`, and
the remaining offset comes from the yield, which depends on the mix of fissioning nuclides. In the committed table
the ratio $A_{137}/B$ falls from $1.256 \times 10^8$ Bq gHM$^{-1}$ per GWd/tHM at $B = 1$ to $1.233 \times 10^8$ at 90
and $1.200 \times 10^8$ at 200 (`measurement/inventory.csv`): linear to within 4.5 percent over the whole grid. Its
weakness as an indicator is the other condition of {prf:ref}`def-inv-indicator`: an absolute activity needs an
absolute efficiency.

A ratio of two caesium activities removes the efficiency. Cs-134 is not a direct fission product to any useful
extent; it is made by neutron capture on stable Cs-133, whose cumulative yield is large.

```{prf:proposition} Cs-134 to Cs-137 ratio grows with fluence
:label: prop-inv-cs134

Assume constant $F$ and $\phi$, neglect burnout of Cs-133 ($\sigma_{133}\phi T \ll 1$) and the independent yield of
Cs-134, and let $\lambda' = \lambda_{134} + \sigma_{134}\phi$. Then

$$
\frac{A_{134}(T)}{A_{137}(T)} = \frac{\lambda_{134}\,\sigma_{133}\,Y^\mathrm{C}_{133}}{\lambda_{137}\,Y^\mathrm{C}_{137}}
\;\phi T\; \frac{h(\lambda' T)}{k(\lambda_{137} T)},
\qquad h(x) = \frac{x - 1 + e^{-x}}{x^2},\quad k(x) = \frac{1 - e^{-x}}{x}.
$$ (eq-inv-cs134)

As $x \to 0$, $h(x) \to 1/2$ and $k(x) \to 1$, so to leading order the ratio is
$\lambda_{134}\sigma_{133}Y^\mathrm{C}_{133}\,\Phi / (2\lambda_{137}Y^\mathrm{C}_{137})$, proportional to the fluence
$\Phi = \phi T$.
```

```{prf:proof}
$N_{133}' = F Y^\mathrm{C}_{133}$ gives $N_{133} = F Y^\mathrm{C}_{133} t$. Then
$N_{134}' = \sigma_{133}\phi N_{133} - \lambda' N_{134}$ with $N_{134}(0) = 0$ gives
$N_{134}(T) = \sigma_{133}\phi F Y^\mathrm{C}_{133}\int_0^T u\,e^{-\lambda'(T-u)}\,\mathrm{d}u
= \sigma_{133}\phi F Y^\mathrm{C}_{133}\,T^2 h(\lambda' T)$, by integration by parts. Divide $\lambda_{134}N_{134}$ by
$A_{137} = Y^\mathrm{C}_{137} F \lambda_{137} T\, k(\lambda_{137}T)$ from {eq}`eq-inv-sat`.
```

Burnup is proportional to the fluence times the macroscopic fission cross section, so the ratio is roughly
proportional to burnup. Detector efficiency, solid angle and heavy-metal mass cancel, up to the known ratio of the
efficiencies at 605 and 662 keV, and cooling multiplies the ratio by the known factor
$e^{-(\lambda_{134} - \lambda_{137}) t_\mathrm{cool}}$. Two effects bend the line in the model. With
$\lambda_{134} = 1.064 \times 10^{-8}$ s$^{-1}$ (`measurement/data/decay_consts.json`) and the 1050.8-day
irradiation, $\lambda_{134}T = 0.966$ and $h = 0.371$ instead of $0.5$, which pulls the ratio down; at constant power
the flux rises as fissile nuclides are consumed, which pushes it up. In `measurement/inventory.csv` the ratio divided
by burnup stays between 0.0089 and 0.0110 per GWd/tHM from 10 to 200 GWd/tHM, and the ratio itself is 0.966 at
90 GWd/tHM (`results/T1.1.json`, `ratios_90GWd`).

## The inventory in this repository

**Long-lived set (`measurement/inventory.py`).** The module integrates a one-group point-depletion model of an
HTR-PM-like pebble from ENDF/B-VIII.0 data. The state holds U-235, U-238, Pu-239, Pu-240, Pu-241, Cs-133, Cs-134,
Cs-137, Zr-95, Nb-95m, Nb-95, Ru-106, Ce-144, Eu-153 and Eu-154 per gHM, plus energy tallies per fissile nuclide.
The right-hand side in `run_model` is {eq}`eq-inv-bateman` with cumulative yields for the pure fission products
(S5 in `measurement/sources.md`, justified by {prf:ref}`prop-inv-prompt`), capture chains Cs-133 $\to$ Cs-134 and
Eu-153 $\to$ Eu-154 (S6) and the Zr-95 branches (S7). One-group cross sections are $\sigma_M + r I_\mathrm{epi}$; the
single free parameter $r$ is fixed by the Pu-239 energy share of 26.7 percent at 80 GWd/tHM quoted from
{cite:t}`inv:zhang2008`, and the two shares not fitted (Cs-137 and Cs-134 from Pu-239) come out as 0.277 and 0.228
against the quoted 0.272 and 0.232 (`results/T1.1.json`, `model.validation_80GWd`).

One point deserves emphasis. The flux is not a constant: at each instant
$\phi = P / \sum_f N_f\sigma_{f}Q_f$ (power normalisation, M1 in `measurement/sources.md`), so the system is
nonlinear in $\mathbf{N}$ and {prf:ref}`thm-inv-expm` applies only piecewise. The module therefore integrates the
ODE with `scipy.integrate.solve_ivp` (LSODA, relative tolerance $10^{-10}$) up to every burnup of the grid and writes
activities at discharge to `measurement/inventory.csv`: 73 rows from 0 to 200 GWd/tHM, 0 then 41 geometric points
from 1 to 45.259 GWd/tHM, then steps of 5. Linear interpolation between rows is within 2 percent at every held-out
grid point (worst 1.29 percent for Cs-134, `results/T1.1.json`, `acceptance`). The function `activity(burnup,
cooling_h, isotope)` interpolates in burnup and applies {eq}`eq-inv-sat`-type decay for cooling: a single
exponential for most nuclides and {eq}`eq-inv-bateman-explicit` for the Zr-95 family ({prf:ref}`ex-inv-zr95`).

**Short-lived set (`measurement/short_lived.py`).** At 55 h cooling many nuclides with half-lives of hours to weeks
still radiate, some within a few keV of the Cs-137 line. A pre-registered screen (Z1 in
`measurement/sources_T1_3.md`) considers every nuclide with an ENDF/B-VIII.0 fission yield, plus Np-239 from capture
on U-238, at 9.2 percent FIMA and 55 h cooling. It keeps a candidate if one of its lines exceeds 1 percent of the
Cs-137 662 keV emission rate, or if a line within 20 keV of 661.657 keV exceeds $10^{-4}$ of that rate; 45 nuclides
pass (`SELECTED`; `results/T1.3.json`, `short_lived.n_added`). Their irradiation model Z2 is
{prf:ref}`thm-inv-saturation` generalised to short chains: constant power for $T = 8.64 \times 10^7 B / P$, fission
rates frozen at their discharge values, an explicit chain through the dominant longer-lived precursor (found by
`_explicit_parents` and `_chain`, at most three generations), all other precursors prompt. The source of a chain
member $x$ fed by $p$ is $Y^\mathrm{C}_x - b\,Y^\mathrm{C}_p$, which by {eq}`eq-inv-cumulative` is the yield of $x$
not passing through $p$. `n_discharge` solves the chain with the augmented exponential of
{prf:ref}`lem-inv-augmented` (`scipy.linalg.expm`), and `activity` applies cooling through an eigendecomposition of
$\mathbf{A}$, valid because the decay constants in each chain are distinct ({prf:ref}`rem-inv-degenerate`). Np-239
uses {eq}`eq-inv-sat` with the U-238 capture rate as source.

```{prf:remark} Stated limitation: one continuous irradiation
:label: rem-inv-limitation

Both modules assume a single irradiation at constant specific power, with cooling starting at its end
(`measurement/inventory_evidence/inventory_evidence.md`, section 3). Real pebbles make several passes with varying
power and time out of core between them; `measurement/sources_T1_3.md` (Z2) calls the model an approximation for this
reason. The published histories collected in the same evidence file differ: the PBMR-400 study
{cite:p}`inv:ornl2023` describes six passes of about 152.4 days, 4.5 days out of core after each, and a pass power that
is highest in the first pass and then decreases, whereas the model irradiates continuously for 1032.3 days at
85.65 W/gHM to reach the 88.41 GWd/tHM of that study's benchmark pebble. By {prf:ref}`thm-inv-history`, Cs-137 and
Cs-134 are insensitive to this to first order, but the saturated short-lived activities scale with the power of the
last pass ({prf:ref}`cor-inv-ratio`). That is where the evidence file finds the largest departures: the short-lived
set carries 72.1 percent of the analytic benchmark dose rate, and the simulated reference-spectrum counts exceed the
published ones by factors from 2.85 (Cs-137) to 17.52 (I-132). No history correction is applied.
```

## In the code

```{list-table}
:header-rows: 1
:widths: 40 60

* - Concept
  - Implementation
* - FIMA to GWd/tHM, {eq}`eq-inv-fima-gwd`
  - `measurement/gen_spectra.py` (`fima_to_gwd`), $Q$ from `logs/T1.1/model_info.json`; value in
    `results/T1.3.json` (`fima`)
* - Specific power and burnup clock, {eq}`eq-inv-b-of-t`
  - `measurement/inventory.py` (`P_SPEC`, `GWD_J_PER_G`)
* - Depletion system {eq}`eq-inv-bateman` with power normalisation
  - `measurement/inventory.py` (`run_model`, `calibrate_r`, `one_group`)
* - Inventory table at discharge
  - `measurement/inventory.csv`, `results/T1.1.json`
* - Cooling, {eq}`eq-inv-sat` and {eq}`eq-inv-bateman-explicit`
  - `measurement/inventory.py` (`activity`), `measurement/data/decay_consts.json`
* - Short-lived screen and chains, {prf:ref}`lem-inv-augmented`
  - `measurement/short_lived.py` (`screen`, `_chain`, `n_discharge`, `activity`, `SELECTED`)
* - Irradiation-history limitation, {prf:ref}`rem-inv-limitation`
  - `measurement/inventory_evidence/inventory_evidence.md`, `history.json`, `per_nuclide.json`;
    `measurement/r3_2/ablations.json` (D1)
* - Sources and assumptions
  - `measurement/sources.md` (S1 to S7, M1, A1 to A8), `measurement/sources_T1_3.md` (Z1, Z2)
```

## Exercises

1. Using {eq}`eq-inv-fima-gwd`, verify the factor 9.114 GWd/tHM per percent FIMA of {prf:ref}`ex-inv-conversion`
   from $Q = 194.08$ MeV and $\bar M = 237.79$ g/mol. By how much does the factor change if $Q$ is replaced by the
   fission-weighted mean of the U-235 and Pu-239 values at a Pu-239 fission fraction of 0.5?
2. For the chain Zr-95 $\to$ Nb-95 (ignore Nb-95m), start from $N_\mathrm{Zr}(0) = N_0$, $N_\mathrm{Nb}(0) = 0$ and
   compute $e^{\mathbf{A}t}$ for the $2 \times 2$ chain matrix directly. Check that it agrees with
   {eq}`eq-inv-bateman-explicit`, and find the time at which the Nb-95 activity is largest.
3. In {prf:ref}`cor-inv-ratio`, suppose the last 10 days of an irradiation run at half the average power and the rest
   at slightly more than average, so that $B$ is unchanged. Use {eq}`eq-inv-history` to compute the relative change
   of $A_s/A_{137}$ for a nuclide with a half-life of 1.68 d and for one with 12.75 d. Which of the two is the more
   history-sensitive indicator?
