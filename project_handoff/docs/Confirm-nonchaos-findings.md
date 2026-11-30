# Confirmation run outside chaos (E1, E2, E3), 2026-11-17

Setup: Panda frozen, Chronos-T5-small single sampled path (num_samples=1), EDM corrector trained per series type on fresh series of the same generator (5000 steps), ODE, sigma0 chosen on 6 validation series by tail (PSD Hellinger^2 + ACF distance). 8 test series, one seed, synthetic. Closed loop 28 chunks x 128, context 512.

## Observed
E1 per-chunk std ratio (pred/real), teacher-forced vs closed-loop (Panda):
- sine_clean: ~1.0 vs 0.8 at chunk 28 (slow drift)
- sine_noisy: ~0.93 vs 0.1 (collapse by chunk ~7)
- ar2_stochastic_cycle: ~0.5 (noisy, 0.35 to 0.65) vs ~0.0
- lorenz_obs_noise: ~0.95 vs ~0.2
Arithmetic check: a perfect noise-free sine forecast of sine_noisy gives sqrt(0.5/0.59)=0.92, so the teacher-forced 0.93 is NOT evidence of one-step shrinkage on that series.

E3 corrector vs Panda (paired over 8 series; win = corrector better):
- sine_noisy: std 0.11->0.87, PSD 0.181->0.077 (win 0.875), ACF 0.279->0.122, W1 0.77->0.10, MSE(all) 0.93->1.41 (win 0.25)
- ar2: std 0.004->0.022 (still collapsed), PSD 0.437->0.084, ACF 0.513->0.182, W1 0.868->0.853 (no change), MSE unchanged (1.175->1.177)
- lorenz_obs_noise: std 0.18->0.86, PSD 0.179->0.021, ACF 0.333->0.116, W1 0.71->0.23, MSE 1.16->1.63
- sine_clean (do-no-harm): PSD same, ACF worse (0.049->0.077), W1 better, MSE 0.67->1.11. FAILS do-no-harm on MSE.
Parrot vs corrector: parrot is better on sine_noisy (PSD 0.020, ACF 0.030, W1 0.067, std 1.015) and on sine_clean (MSE 0.062); corrector clearly better only on lorenz_obs_noise; ar2 mixed (similar PSD/ACF, parrot far better on std and W1).
MSE of predicting the context mean ("zero") is ~1.0 to 1.18; corrected arms exceed it on 3 of 4 types.

E2 Chronos single sample: sine_noisy std 0.77 (median version was 0.46), ar2 0.53 (0.02), lorenz_obs_noise DIVERGED (std 3.19, MSE 204, mean over 8 series, so at least one blow-up). MSE higher than Panda on sine_noisy and ar2. Chronos+corrector rescues the Lorenz blow-up (MSE 1.46).

sigma0 chosen: sine_clean 1.0, sine_noisy 1.0 (lower edge of grid; scores nearly flat 0.194 to 0.196), ar2 1.5, lorenz 1.5.

## Reading (confidence)
- Collapse on sine_noisy and noisy Lorenz is a closed-loop (feedback) effect, not a one-step std shrinkage: high confidence in the observation, LOW confidence in why. Not established: why a roughly 7% per-chunk loss compounds (0.93^28 ~ 0.13 matches, but a pure noise-free forecast would not decay).
- AR2 shows genuine one-step shrinkage (teacher-forced ~0.5), consistent with a decaying conditional mean (0.985^128 ~ 0.14). Medium confidence.
- The corrector restores variance and spectral shape on 3 stochastic types and costs roughly +0.45 MSE (variance-preserving sample paths have about 2x the MSE of the mean). Medium-high confidence for this setup (8 series, 1 seed). Sign test 8/8 gives p~0.008; 7/8 gives p~0.07.
- On ar2 the PSD/ACF gain is not a distribution recovery: std ratio stays 0.02 and W1 unchanged. The selection criterion (PSD+ACF) is shape-only, so it can pick a sigma0 that does not restore amplitude. Our criterion flaw.
- Parrot is the strongest competitor outside chaos for near-periodic series; the corrector does not beat it on sine_noisy.

## Alternatives not yet excluded
Why closed-loop decays: (a) compounding amplitude loss, (b) input distribution shift (own outputs are smoother than training inputs), (c) mean reversion toward the context level inside the model.

## Next (cheap)
1. Smoothed-teacher-forcing test (replace real history by a smoothed version, no feedback) to separate (a) from (b).
2. Re-select sigma0 with std ratio and W1 in the score, wider grid (<1 and up to 5), medians as well as means.
3. Lambda dial: x = flawed + lambda (corrected - flawed) inside the loop, lambda in {0,.25,.5,.75,1}; report the distribution-vs-MSE frontier per type.
4. Gate: needed (sine_clean harm, parrot dominance). Candidate signal: agreement between Panda chunk and its own denoised version.
5. Metric decision with Toan and Flora.
