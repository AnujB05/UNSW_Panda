# confirm7 design and fixed read-out rules (written before results), 2026-11-17
Panda only, same 8 test series per system, one seed. Reuses corrector checkpoints and confirm4 sigma0 selections. Halvorsen replaced by halvorsen14.

## Found while building (no Panda needed)
- corrlib "halvorsen" (a=1.89) is NOT chaotic: Benettin lambda1 about 0.02, parrot MSE 0.097. halvorsen14 (a=1.4): lambda1 about 0.70, parrot MSE about 2.0. This explains the earlier Halvorsen anomaly (parrot MSE 0.10 everywhere). Both numbers are from a short stub-test audit (n_ic=2, T=60); the notebook reruns it properly. The earlier long-horizon Halvorsen tail-KL result still needs to be checked for which variant it used.
- DynaBase (alpha=1.006) diverged over 3584 steps from a 512-step library in a stub test; excluded from confirm7.
- Stub validity check (4 series, tiny sample, NOT evidence): dc_ratio and irrev separate an IAAFT surrogate of the real tail from the real tail strongly on lorenz63 and lorenz_obs_noise; kl_rg, sig_mmd and sf_half separate AR-of-real much more than IAAFT-of-real; on sine/ar2/quasi-periodic most metrics barely separate IAAFT from the floor. The real notebook run gives the proper 8-series numbers.

## New metrics (computed by us, compare arms to each other only)
kl_rg (state-space KL real||gen), sig_mmd (depth-3 signature MMD), dc_ratio / dc_abs (one-step consistency under kNN model fitted on real train), irrev (time-reversal asymmetry), sf_half (structure function p=0.5, variogram-type, not a proper scoring rule), lyap_ratio (Rosenstein, chaos only), copy ratio, plus PSD/ACF/W1/std/MSE.
Arms: panda, v1, v2, recipe (best validation score2 among panda/v1/v2/ar), parrot, ar, iaaft_ctx, knn (analog forecaster, closed loop).

## Fixed read-out rules
1. Metric usable on a system only if IAAFT-of-real and AR-of-real are both >= 3x floor there.
2. Corrector claim needs paired wins >= 6/8 and |z| >= 2 vs ar, iaaft_ctx and knn on usable metrics; then check copy > 0.5 and MSE cost.
3. Chaos: lyap_ratio in 0.7 to 1.3 as supporting evidence only.
4. Recipe counts only if within noise of the best fixed arm.
5. If knn or ar ties the corrector on every usable metric, the claim narrows on that system.
6. Halvorsen audit: halvorsen lambda1 near 0, halvorsen14 near 0.7.

## Caveats
AR under-shoots amplitude on some series; iaaft_ctx concatenates unsmoothed 512-step blocks; sigma0 was selected with score2 (PSD/ACF/W1), which favours linear surrogates, so corrector arms are tuned against the new metrics; dc_ratio depends on a kNN model fitted on the same generator family; signature/structure-function settings not tuned; Panda only; no real data.
