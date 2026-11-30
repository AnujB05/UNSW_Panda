# confirm5: failure anatomy of Panda's long rollouts, 2026-11-17
Panda only, 8 test series per type, one seed, no training. 8 DCT bands of 16 coefficients each (band 0 = lowest). Bands with real energy < 1e-4 of the total are greyed in the plots; the printed ratios are NOT masked.

## A. Band energy (relative to chunk start), teacher-forced (TF) and error/real
- Stochastic series (sine_noisy, lorenz_obs_noise, ar2, ar1_slow): TF energy ratio about 1 (ar2 .6, ar1 .5) in band 0, then 0.1 and falling to ~0 in high bands. TF error/real is about 0.02 to 0.1 in band 0 and about 1.0 in every other band, i.e. Panda predicts almost no energy there. Failure = MISSING energy (an over-smooth, low-pass output), not additive noise.
- Closed-loop late: all bands collapse to ~0 on these series, band 0 included (sine_noisy band 0: .01).
- Smooth deterministic series (sine_clean, lorenz63, rossler): TF energy ratio >1 and rising with band (sine_clean up to 17x, lorenz63 up to 204x, rossler up to 265x in band 7); error/real equals the same. Panda's output has EXCESS high-frequency energy (roughness). Caveat: those bands carry <1e-4 of the real energy, so the absolute size of the excess is not shown; for rossler and lorenz63 the plot only shows bands 0-1.
- quasi_periodic: TF/CL ratios about 1 up to band 2 then falling (0.01 at band 7); error/real rising from 0.01 to 1.
- Reading: two distinct failure modes (missing energy vs excess roughness). Medium-high confidence in the observation; the absolute size of the roughness is not shown.

## B. Response to amplitude scaling
Output std / input std is flat across alpha 0.2..1 for every series (flat to ~1e-5): Panda is scale-equivariant at one step. Values: sine_clean 1.00, sine_noisy .92, ar2 .48, lorenz_obs .94, quasi .99, ar1_slow .42, lorenz63 1.00, rossler 2.17 (not interpretable: its last context chunk is not representative). The values match the TF std ratios and, for sine_noisy, sqrt(signal var / total var) = .92.
Reading: no amplitude-dependent contraction at one step; Panda has no absolute amplitude reference (instance normalisation), so the corrector's reference comes from normalising by the real initial context. It does not explain the accelerating loss in G1; a test varying the input noise fraction at fixed amplitude is still missing. The closed-loop gain-vs-amplitude scatter is too noisy to read (shape also changes).

## C. Rescale baseline (match chunk std to the real context chunks, nothing else)
It restores std but not shape. sine_noisy: PSD .072, ACF .101, W1 .120, MSE 1.78 vs v2 .014/.085/.034/1.54. ar2: .199/.385/.249/2.14 vs v2 .010/.100/.138/2.12. ar1_slow: PSD .229 (panda .219), W1 .555 vs v2 .031/.114/.513. lorenz63: .162/.373/.435/2.00 vs v1 .010/.111/.394/1.51. rossler worse than panda on PSD (.105 vs .054). sine_clean: rescale fixes W1 (.274 to .031) and PSD/ACF but MSE rises .57 to 1.14. quasi_periodic: PSD .124 to .047, v1 .006.
Reading: the learned corrector contributes spectral shape beyond amplitude on stochastic and chaotic series (medium-high confidence, 8 series). Rescale is a crude baseline; a context-spectrum surrogate (AR fit on the context, sampled) is the missing stronger simple baseline.

## Implications (hypotheses, not tested)
1. Frequency-split correction: keep Panda's bands where TF error/real is small, regenerate the rest (RePaint-style projection of trusted DCT bands inside the ODE), no retraining.
2. Choose the correction type per failure mode: small-sigma0 denoising (v1) for roughness; noise-start generation (v2) for missing energy. Estimate the mode from an in-context backtest (leakage risk to check).
3. Add the context-spectrum surrogate baseline.

## Caveats
Ratios of means (dominated by high-energy chunks); one seed; 8 series; masked bands; response-curve y-axes have 1e-5 offsets (they are flat); Halvorsen excluded (its test series looked periodic).
