# G1 multi-step feedback and G2 ar2 repair, 2026-11-17
Panda only, 8 test series (G1) / 6 validation series (G2), one seed, synthetic. Follows Confirm2-feedback-and-dial-findings.md.

## G1: std ratio vs number of own chunks fed back (m), starting from real history at chunk 0, 6, 12
- The curves for the three start offsets coincide (sine_noisy: 0.93/0.91/0.91 at m=1, ~0.31 at m=5, ~0.15 at m=10; lorenz_obs_noise 0.99/0.95/0.90 at m=1, ~0.5 at m=5, ~0.2 at m=10). So the loss depends on the NUMBER of feedback steps, not on the absolute time.
- Median own-amplitude gain per step: sine_clean 0.994, sine_noisy 0.876, lorenz_obs_noise 0.819, ar2 0.664. A constant-gain model (g^10 = 0.94, 0.27, 0.14, 0.02) is roughly right for the orders of magnitude, but the real curves are not geometric: sine_noisy and Lorenz accelerate after m=3 then flatten at 0.1 to 0.2; ar2 loses most at m=1.
- Confidence: high that it is a function of m (3 offsets agree, 8 series). Medium that it is a contraction of the model's own outputs. Mechanism (why gain<1, why it accelerates) not identified; alternatives: mean reversion inside the model, state-dependent gain (lower amplitude => stronger shrink), a noise-fraction effect.

## G2: corrector variants (validation, 6 series)
ar2: default ODE from the flawed chunk cannot restore amplitude at any sigma0 in 3..20 (median std 0.05 to 0.10, W1 0.79 to 0.83). Dropping history does not help (std 0.09 to 0.19). Starting from noise (noise_init) does: sigma0 3 to 20 gives median std 0.54 to 0.89, W1 0.387 to 0.145, PSD 0.059 to 0.014, ACF 0.220 to 0.106, MSE 1.49 to 2.17. The collapsed flat start chunk was the problem, not history conditioning.
sine_noisy: noise_init at sigma0=3 gives std 1.00, W1 0.041, PSD 0.017, ACF 0.117, MSE 1.69, versus default (std 0.88, W1 0.106, PSD 0.083, ACF 0.140, MSE 1.48). Larger sigma0 worsens PSD/ACF here; best sigma0 differs by type.
MSE note: a correct sampler on an unpredictable series has MSE about 2x the series variance (two independent draws). ar2 noise_init at sigma0=20 gives 2.17, parrot on the earlier test gave 2.0. So the cost is structural, not a flaw.
Caveats: validation series only, one seed, noise_init sigma0 grid edges (3 and 20) binding in opposite directions for the two types, chaotic systems not re-tested with noise_init.

## Next
1. Method v2 candidate: noise-initialised start + amplitude-aware sigma0 selection; evaluate on test for the 4 types, plus recheck on the 6 chaotic systems (no regression?), against parrot and DynaBase.
2. Gate: sine_clean harm; candidate signals = Panda chunk std vs context std, denoiser residual.
3. Metric decision with Toan and Flora.
