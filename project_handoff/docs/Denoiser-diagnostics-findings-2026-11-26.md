# Denoiser diagnostics Q1/Q2 findings (chaotic T1 dev, 504 windows / 42 systems) - 2026-11-26

Pre-registration: Denoiser-diagnostics-Q1-Q3-preregistration-2026-11-26. Scripts dn_chaos2.py; rows results_confirm13/dn2/{tf_rows.csv,dn2_rows.csv}. D1 = original denoiser (last 64 context steps + B's forecast); D2 = D1 + 33 value quantiles + 65-bin log-Welch spectrum of the full 512-step context. Same 6000 training triples, steps, seeds (0,1).

## Q1 - teacher-forced chunk quality (true past, one chunk, no chaining; mean over chunks 3-6 and systems)
| arm | marg | psd | spread (truth~1) | MAE |
|---|---|---|---|---|
| B forecast | 0.261 | 1.29 | 0.80 | 0.40 |
| IAAFT of context (first 128 of a 512 surrogate) | 0.321 | 1.36 | 1.20 | 1.11 |
| noise floor (true chunk of another window, same system) | 0.297 | 0.43 | 1.15 | 1.01 |
| D1_A (noise start) s0/s1 | 0.875/0.870 | 1.76/1.74 | 1.18 | 1.26 |
| D1_A0 | 0.301 | 1.54 | 0.99 | 0.58 |
| D1_RF | 0.261 | 1.57 | 0.83 | 0.42 |
| D1_Aunc | 0.874/0.887 | 1.74 | 1.15 | 1.31 |
| D2_A | 0.867/0.865 | 1.57 | 1.15 | 1.24 |
| D2_A0 / D2_RF | 0.303 / 0.262 | 1.46 / 1.54 | 0.99 / 0.83 | 0.57 / 0.42 |
Reading: Q1-OFF holds (D1_A marg = 2.7x IAAFT, 2.9x noise floor, with true context and no chaining). Observation: with a true context, D_A's chunk is as far from the truth in MAE (1.26) as a random chunk of the same system (1.01), i.e. it behaves like an unconditioned prior sample.
Caveat: the chunk-level spectral distance behaves oddly (IAAFT 1.36 vs noise floor 0.43). gap_check.iaaft_roll takes the first n_steps of a 512-step surrogate; a plausible (UNVERIFIED) cause is high-frequency power in the surrogate (circular wrap, finite iterations) against very smooth true flows, with log-spectral distance dominated by the high bins. psd comparisons at chunk level are not used for conclusions; marginal distance is.

## Q2 - context statistics
Teacher-forced: D2_A marg / D1_A marg = 0.99, psd 0.89 (threshold 0.8 on both): Q2-HELPS (teacher-forced) fails.
Rollout (768 steps, ratios to B): D2_RF MAE 1.10/1.07/1.06/1.04, psd 0.98-1.02, marg 0.98-0.99 (null as D1_RF). D2_A0 MAE 1.74/1.56/1.46/1.31, psd 0.87, marg 0.93 [0.84,1.04] (D1_A0: 0.87, 0.98). D2_A MAE 4.05/3.28/2.95/2.66, psd 0.93, marg 2.8-2.9 (D1_A: 3.1-3.2). No D2 role passes DN2/DN3; the context statistics change little. Q2-HELPS (rollout) fails.
Training: D2 held-out loss 0.622-0.624 vs D1 0.627-0.636; train loss ~0.5: still overfitting.

## Reading
Candidate (a) "D lacked the long-context statistics" is not supported by this test. Q1-OFF says the noise-start sampler is off-attractor even when not chained. Not established: why. Candidates (none tested): (1) too little data for pure-noise sampling (6000 chunks from 2000 windows, overfit); (2) the samples are not anchored to the current state (MAE at the level of a random chunk suggests weak continuity with the last context value; a direct check of |first chunk step - last context value| for D_A samples vs truth has NOT been done); (3) sampler settings (sigma 6->0.02, 8 Heun steps) unsuited to the data scale; (4) per-window rescaling hides amplitude/shape differences between systems; (5) the chunk/"fix B's long-horizon distribution" formulation itself.
What this does not show: that denoising cannot work; it shows that this denoiser, at this data size, does not and that adding context statistics does not fix it.
Alternatives for the RF/A0 null: they stay close to B because they are anchored to B's forecast (RF is nearly the identity at sigma 0.15); no learned change in distribution.

## Not done
Continuity check; more training data (D target is real data, needs no Panda call except B conditioning); longer-block D; closed-loop training; non-chaotic type.
