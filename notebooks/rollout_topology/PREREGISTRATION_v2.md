# Pre-Registration: Robustified Rollout-Decay / Channel-Count Diagnostic (v2)

**Purpose:** resolve, with a fixed decision rule, whether the flow-matching /
bridge formalization direction (Toan's notes, connected to rollout idea #16)
is motivated by evidence -- or whether a simpler existing explanation
(channel independence) already accounts for Panda's rollout-structure
advantage, making FM unnecessary for this purpose.

**Why v1 could not resolve this:** three reruns of the v1 notebook showed
(a) Chronos's `num_samples=1` makes every call a genuine independent
stochastic draw (already-documented project finding, reconfirmed here),
(b) Panda's published checkpoint showed run-to-run swings consistent with,
but not yet directly confirmed as, the same GPU-algorithm-selection
non-determinism documented for `baseline_100k`, (c) N=128/192 gates failed
even after fixing the reconstruction bug -- possibly a structural data-length
limit for GP dimension estimation at that N, not just noise. v2 addresses
all three directly rather than re-running the same design and hoping for a
different answer.

**Additional correction, found after diffing three versions of
`g1_correlation_dimension.ipynb` in the repo's `duplicate_review/` folder
(genuinely different content, not download duplicates despite misleading
`__1_`/`__2_` naming):** the version treated as source-of-truth so far used
`simulate_double_pendulum_corrected`, an RK45 integrator for Double
Pendulum -- but a later revision (confusingly named `__1_`, not `__2_`)
explicitly dropped Double Pendulum after finding RK45 "only partially
helped (1.77x drift, non-monotonic with integration length) because RK45
is not a symplectic integrator" for this long chaotic Hamiltonian system.
A proper fix needs a symplectic (leapfrog/Verlet) integrator, not yet
built anywhere in this project. This affects G1's original Double
Pendulum headline too, not just this diagnostic.

## Design

- **Systems (fixed, 4 -- Double Pendulum excluded, see above):**
  lorenz_rho10, rossler, burgers_nu1p0, harmonic. If a symplectic Double
  Pendulum integrator is built later, it can be added as a 5th system in a
  follow-up run, not retrofitted into this one.
- **n=8 independent trajectories per system**, distinct seeds (fixed list,
  not chosen post-hoc): seeds 42-49. This addresses single-trajectory
  sampling error -- the thing repeated reruns of one trajectory cannot fix.
- **Chronos stochasticity control:** `num_samples=20` per forecast call.
  Correlation dimension is computed PER SAMPLE and the resulting `d_hat`
  values are averaged (not: average the raw trajectories first, then embed --
  that would smooth out real geometric structure and bias the estimate low).
- **Panda stochasticity control:** attempt
  `torch.use_deterministic_algorithms(True)` plus deterministic cuDNN flags.
  Whether or not that fully stabilizes it, each forecast is additionally run
  `PANDA_REPEATS=3` times and the spread (not just the mean) is reported --
  measuring the residual stochasticity directly rather than assuming it away.
- **Gate methodology:** small-N gates (N=128,192,336) are run on
  `N_GATE_REPEATS=8` independent realizations of each test signal
  (sine/Lorenz/noise) rather than one. PASS if the median estimate across the
  8 realizations meets the ORIGINAL tolerance (same thresholds as
  `g1_correlation_dimension.ipynb`'s Cell 6 -- not relaxed). This addresses
  gate-outcome flakiness from a single random draw, observed directly in v1
  (N=192's gate result plausibly could flip on a different single draw).
- **If N=128/192 still fail under this more robust gate:** treat this as a
  **structural finding**, not a bug to keep chasing -- per this project's
  estimator-validity rule, check the finding against literature-documented
  minimum-N requirements for Grassberger-Procaccia at the relevant embedding
  dimension before spending further effort trying to force it to pass.

## Decision rule (fixed now, before any data is seen)

Computed per system: paired Wilcoxon signed-rank test (n=8 trajectories) on
Panda's vs Chronos's dimension-error at H=336; and for Part B, paired test on
1-channel vs 3-channel dimension-error gap.

- **PURSUE FM** if: (a) Panda's H=336 advantage is significant (p<0.05) and
  same-direction in >=3/4 systems, AND (b) the channel-count check does NOT
  show a significant gap reduction under 3-channel context (i.e.
  channel-independence does NOT explain the advantage), AND (c) at least one
  of the N=128/192 gates passes under the aggregated criterion (so an actual
  decay shape is measurable, not just an endpoint).
- **DO NOT PURSUE (simpler explanation suffices)** if: the channel-count
  check DOES show a significant gap reduction, OR the H=336 advantage does
  not replicate significantly in most systems.
- **INCONCLUSIVE** if H=336 replicates and channel-count doesn't explain it,
  but N=128/192 gates still fail even aggregated -- in this case, recommend
  dropping the decay-CURVE claim specifically (not measurable with this
  instrument) and basing the FM decision on H=336 + channel-count alone.

This rule is applied automatically in the notebook's final cell, not
interpreted after the fact.
