# confirm7 results, 2026-11-18
Panda only, 8 test series per system (4 for the 10,000-step check), one seed, synthetic data. Correctors were trained for 5000 steps (earlier default was 12000). Judged against the rules fixed before the run (Confirm7-design-and-readout-rules.md).

## 0. Halvorsen
halvorsen14 is chaotic (parrot copy fails, Panda collapses); the old a=1.89 variant is periodic (earlier audit: lambda1 about 0.02, parrot MSE 0.097). Resolved as a data problem.

## 1. Validity (rule 1: usable only if IAAFT-of-real and AR-of-real are both >= 3x floor)
Sanity pass: IAAFT-of-real leaves PSD, ACF and W1 at the floor everywhere, as it should.
- dc_ratio: usable on sine_clean, lorenz63, lorenz_obs_noise, rossler, halvorsen14. Fails on ar1_slow, ar2, sine_noisy, quasi_periodic.
- kl_rg: usable only on sine_clean, rossler, halvorsen14 (IAAFT/floor 3.6, 6.1, 7.5). Fails on lorenz63 (2.2), lorenz_obs_noise (1.9), quasi_periodic (2.6) and all linear-stochastic series.
- sig_mmd, irrev, sf_half: IAAFT/floor never reaches 3 on any system except irrev on rossler (4.3). So signature MMD, as implemented here (depth 3, windows 48, standardised RBF), does NOT detect destroyed nonlinear structure. The literature-tool claim that it "perfectly separates" is not reproduced. Cause not isolated (low power with about 80 windows, settings, or genuinely weak); low confidence.
- On ar1_slow, ar2_stochastic_cycle, sine_noisy and quasi_periodic NO metric passes. No corrector claim is possible there from these tests.
- dc_ratio floors are tiny on deterministic series, so ratios reach 1e3 to 1e4; use dc_abs (log). dc_ratio is also partly circular for the knn arm (kNN forecaster vs kNN one-step model), and parrot scores about 1 because it copies real data.

## 2. Corrector vs baselines on usable cells (rule 2: wins >= 6/8 and |z| >= 2)
- vs Panda: v1 beats Panda on kl_rg on all three chaotic systems (wins 1.0; z -13.7 lorenz63, -4.6 rossler, -25 halvorsen14 for the recipe/v1). State-space plots agree. Repair of Panda on chaos at 3584 steps: supported.
- vs ar: supported on lorenz63, rossler, halvorsen14 (v1).
- vs iaaft_ctx: mixed (rossler kl_rg: IAAFT better, z +6; halvorsen14 kl_rg: v1 better, z -3.8).
- vs knn (analog forecaster fitted on the same train series, no Panda): knn is BETTER than v1/v2/recipe on every usable cell. kl_rg: halvorsen14 .251 vs v1 1.09; rossler .638 vs 4.59; sine_clean .016 vs v2 .028. dc_abs: knn .58/.60/.14 (halvorsen14/lorenz63/obs-noise) vs v1 3.1/3.0/1.4. Also better on PSD, W1 and Lyapunov ratio on the chaotic systems (knn 1.03, 1.15, 0.92 vs v1 1.09, 1.12, 0.53). Rule 5 (claim narrows) is triggered, and more strongly than "tie".
- On sine_clean and quasi_periodic parrot is at the floor on most metrics.
Net: the corrector fixes Panda, but at equal per-system training data a simple analog forecaster does at least as well on the metrics that passed validity.

## 3. Recipe (rule 4)
Chose panda (sine_clean), v2 (sine_noisy, ar2, quasi, halvorsen14), v1 (lorenz_obs_noise, lorenz63, rossler), ar (ar1_slow). Selection uses score2 (PSD/ACF/W1), so it picked Panda on sine_clean although kl_rg and dc_abs are far worse for Panda there (2.7 vs 0.03), and v2 on halvorsen14 although v1 is better on dc_abs (3.1 vs 5.1). Recipe not validated.

## 4. Lyapunov ratio (rule 3)
Not reliable: Panda scores 0.81 on halvorsen14 while its std ratio is 0.018. Treat as noise.

## 5. 10,000-step check (4 series, tail 4096, means)
kl_rg panda / v1 / v2: lorenz63 62 / 131 / 132 (corrector worse); rossler 39 / 33 / 36 (no clear gain); halvorsen14 60 / 4.2 / 0.97 (clear gain). PSD and std ratio improve in all three (e.g. lorenz63 std 0.05 to 0.91 / 0.80). So the 3584-step state-space gain does not hold uniformly at 10,000 steps. n=4, means not medians, one seed; mechanism not identified (alternatives: error accumulation over more chunks than training windows covered; lobe-occupancy sensitivity of KL; a few bad series).

## Confidence
- Corrector repairs Panda's collapse on chaos at 3584 steps: medium to high.
- A kNN analog matches or beats it on the same data in low-D chaos: medium to high on these three systems; confounders: 5000-step corrector, sigma0 selected with linear-friendly score, in-system low-D deterministic data favours analogs, dc partly circular.
- No valid metric on linear-stochastic series: high (it is what the validity test shows).
- Gain persists at 10,000 steps: low.
