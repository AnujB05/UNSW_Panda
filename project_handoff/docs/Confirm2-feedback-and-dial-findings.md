# Follow-up run (F1 feedback step, F2 sigma0 v2, F3 lambda dial), 2026-11-17
Same setup as Confirm-nonchaos-findings.md (Panda, 8 test series, one seed, synthetic, corrector trained per type, 5000 steps).

## F1: one feedback step (mean std ratio over chunks 1..27, read off the plot)
- sine_clean: teacher-forced 1.0, own chunk 1.0, own+noise 1.0 (no effect)
- sine_noisy: TF ~0.92, own chunk ~0.87, own+noise ~0.90 (small drop, within chunk-to-chunk wiggle ~0.03)
- lorenz_obs_noise: TF ~0.95, own chunk ~0.93, own+noise ~0.83 (noise made it worse)
- ar2: TF ~0.5, own chunk ~0.22, own+noise ~0.15 (large drop; noise did not help)
Reading: one feedback step is nearly harmless on sine_noisy and noisy Lorenz, yet the full loop collapses to 0.1 to 0.2, so the collapse needs several steps (compounding) on those. On ar2 one step already cuts the amplitude by more than half. "Missing noise in the input" (input-shift by smoothness) is not supported: arm B did not recover arm A. Low-medium confidence (8 series, effects 0.03 to 0.05 on sine_noisy). Multi-step feedback was not tested.

## F2: sigma0 with amplitude-aware score
Chosen: sine_clean 1.0, sine_noisy 1.5, ar2 5.0 (top edge; scores fall monotonically 5.36 to 3.27 so the grid is too small), lorenz 1.5. sine scores are nearly flat (0.15 to 0.17, 0.42 to 0.45): sigma0 weakly determined there.

## F3: lambda dial (mean over 8 series; std = median tail std ratio)
- lorenz_obs_noise: std 0.09, 0.10, 0.54, 0.85, 0.95 for lam 0, .25, .5, .75, 1; MSE 1.17, 1.16, 1.38, 1.60, 1.74. lam=0.75 has the best PSD (0.023), ACF (0.132), W1 (0.199) and lower MSE than lam=1 (PSD 0.044). Corrector dominates parrot on all metrics. A clean frontier.
- sine_noisy: lam>0 gets PSD 0.077 for every lam (saturates at 0.25); W1 improves with lam (0.185 to 0.102). MSE is non-monotone (0.93, 1.52, 1.27, 1.42, 1.13), lam=1 is the lowest of the corrected arms. No benefit from mixing. Parrot still wins PSD/ACF/W1, corrector wins MSE (1.13 vs 1.56).
- ar2: PSD jumps 0.587 to 0.034 at lam=0.25 and stays; std only reaches 0.10 at lam=1; W1 stays 0.79 to 0.85. MSE unchanged (1.18). The gain is spectral shape only; amplitude is not restored. Parrot has std 0.92 and W1 0.22.
- sine_clean: lam=0 has MSE 0.69; every lam>0 raises it to 1.07 to 1.34 and worsens ACF. Parrot MSE 0.062. A gate is needed.

## Alternatives not excluded
- Collapse mechanism: per-chunk amplitude gain g<1 compounding (0.95^28 ~ 0.24); mean reversion inside the model; something that only shows up after several feedback steps.
- ar2 failure: sigma0 still too small (edge of grid); flat start chunk cannot be repaired by a short ODE; the corrector's history/anchor conditioning feeds the collapsed history back (self-consistent low-amplitude solution).

## Next
1. Multi-step feedback test (1, 2, 3, 5, 10 own chunks) on Panda, to test the compounding gain directly.
2. ar2 only: sigma0 up to 20, noise_init, use_hist=False.
3. Gate design (sine_clean harm; lam non-monotone on sine_noisy).
4. Ask Toan and Flora the metric question; show them the frontier.
