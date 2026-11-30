# sigma0 identity-limit sweep, chunk 1 only (12 dev chaotic systems, one run, 3 seeds for 'ode') - 2026-11-21

Cell: c13_sigma0_sweep_cell.py. ratio = corrected MSE / Panda MSE (normalised by context sd), median over series then systems. rel_change = ||corrected-Panda||/||Panda||.

## Results (ratio96 | rel_change | fraction of systems with ratio96 <= 1.05)
ode (SDEdit: noise to sigma0 then denoise): 0.02: 1.001|.023|1.00; 0.05: 1.010|.054|.83; 0.1: 1.039|.103|.58; 0.2: 1.130|.181|.08; 0.5: 1.514|.334|0.00 (ratio32 at 0.5 = 2.29).
tweedie (one-shot posterior mean): 0.02: 0.999|.006|1.0; 0.05: 0.999|.015|1.0; 0.1: 1.001|.026|1.0; 0.2: 1.016|.047|.83; 0.5: 1.082|.113|.50.
wiener (linear shrinkage, no network): 0.2: 1.002|.016|.92; 0.5: 1.059|.063|.50.
frac_gain96 (ratio<0.95) = 0 in every mode and sigma0. Seed spread of ratio96 (ode): 0.001 to 0.05.

## Readings against the pre-stated rules
- ode: rule outcome B (no sigma0 with rel_change >= 0.10 passes; sigma0=0.1 has rel .103 but only 58% pass). Thresholds are borderline (sigma0=0.05 passes with rel .054; rule C needs rel <0.02 and ode's smallest is .023), so state it as: harm grows smoothly with sigma0 and never turns into gain.
- tweedie: harmless only for <=5% change (rule C/B mixed).
- Gain: none anywhere (best ratio .997). Observation, high confidence for these 12 systems / chunk 1.
- Cross-check: ode sigma0=0.5 ratio96 1.51 vs stored acal_ref C3 value 1.63 at h=96 (same regime, different run/seed); consistent within ~7%.

## Interpretation (hypotheses, not isolated)
1. The learned denoiser gives no pointwise gain over Panda's chunk. Tweedie vs wiener differ by <=0.04 in ratio, i.e. the network adds little beyond Gaussian shrinkage pointwise (medium confidence; one checkpoint).
2. Sampling adds extra harm: ode 1.51 vs tweedie 1.08 at sigma0=0.5. Consistent with the 'sample vs mean ~2x MSE' hypothesis from C3 (medium). Alternatives: ODE integration error; SDEdit noise injection effects.
3. Harm is largest at the start of the chunk (ratio32 > ratio96 > ratio128). Alternatives: Panda's near-term error is smallest so any perturbation gives a large ratio; seam discontinuity with the last observed value. Not separated (absolute MSE and seam analysis not done).
4. Why no gain (competing): (a) corrector trained only on real trajectories, never saw Panda's error pattern so cannot know which direction Panda is off; (b) 32-sample conditioning is less informative than Panda's 512-sample view; (c) denoiser acts as a smoother toward p(chunk | last value), no better than Panda. Only (a) is addressed by a forecast-conditioned residual model trained on Panda-truth pairs (plan E-A mode iii).

## Decision
Small-sigma0 refinement mode is neutral at best pointwise in the current design. Any pointwise gain needs new information (full context and/or learned Panda error structure). Cheap optional diagnostic not yet run: cosine between (corrected-Panda) and (truth-Panda) per series (alignment of the change with Panda's true error).
