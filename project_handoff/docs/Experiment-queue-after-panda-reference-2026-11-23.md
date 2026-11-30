# Experiment queue after the Panda reference (written 2026-11-23, BEFORE any combination or long-horizon result)

Working hypothesis (user's, to be tested, not established): regression supplies pointwise skill; a denoiser / surrogate supplies distribution (long-horizon statistics). Evidence so far: regression half supported in-system at h32 (matches/beats zero-shot Panda on 2 of 3 systems: AR-relative MAE 0.127 / 0.395 / 0.153 vs Panda 0.421 / 0.153 / 0.204, one seed, 24 windows, in-system vs zero-shot). Denoiser-for-distribution half: NOT supported by any run so far (confirm12: trained net adds nothing beyond wrapper; V3N: surrogate-started v2 corrector adds nothing at sigma0 >= 0.1, with a handicapped net). Do not state either half as established.

## Stage 0 (running, ~75 min): forecast-conditioning forms on A2, A3, seed 0
F3 = wide-noise denoiser with forecast token (zoo: none .15, hold .10, ar .40, corrupt .20, shifted .15); RES = same plus residual target (net predicts y - forecast). Test conditions: none, AR, shuffled AR, Panda (plug-in, never seen in training), shuffled Panda. Readouts: MAE of sample mean at h16/32/128 as ratio to Panda MAE and to AR MAE.
- Q1 forecast used: ar_shuf / ar >= 1.05 at h32 (all-level median).
- Q2 Panda plug-in works: panda-cond MAE < none-cond MAE AND panda-cond / Panda MAE <= 1.03 (do-no-harm tolerance) at h32 on A2 and A3.
- Q3 beyond Panda: panda-cond / Panda MAE <= 0.95 on both (gain).
- Failure: panda-cond worse than Panda by > 3% -> the residual/forecast idea gives nothing beyond Panda at this scale.
Alternatives if it fails: forecast ignored because the AR forecast seen in training is much worse than Panda (distribution shift of the forecast); net too small; one seed.

## Stage 1: train and SAVE checkpoints (A1, A2, A3; seed 0; 4000 steps; 0.25M net; ~33 min per arm, 2 processes)
Nets: R = direct L1 regression; W2 = wide-noise denoiser with 25% high-noise mixture and standard low-noise coverage (keeps the low-noise regime PDE-Refiner says matters). Add model.save() at the final step. Needed for Stage 2 (current runs do not save).

## Stage 2: long-horizon test (inference only, same split, dev systems, no test split)
Sources: (a) R chained; (b) W2 sampled chained; (c) R + IAAFT/spectral projection onto the context; (d) IAAFT-started W2, sigma0 in {0.25, 0.5, 1}; (e) hand-off: R for the first k chunks, then (c) or (d). Baselines: IAAFT of the context (the bar), ridge-AR, hold; Panda raw where available. Metrics: D_stsp, D_H, kl_rg (as in confirm12), VPT, MAE at h32/128, per-level breakdown.
- L1 distribution half supported: some arm beats IAAFT of the context on D_stsp AND D_H AND kl_rg on >= 70% of systems (here 2 of 3 systems; read as indicative only, add systems).
- L2 pointwise half survives rollout: (a) MAE at h128 <= Panda on >= 2 of 3.
- L3 denoiser adds nothing: (b) and (d) not better than (c) by >= 0.5 nat D_stsp on >= 2 of 3 -> the learned denoiser is not the source of distribution quality (consistent with confirm12 H2).
- Alternatives: any benefit is the projection step, not the nets; exposure bias in chaining; Lyapunov-time mismatch across sampling levels.

## Stage 3: Panda in the loop (12 dev systems)
Mean = Panda forecast; residual/forecast-conditioned net from Stage 0/1 plus projection. Do-no-harm: MAE <= Panda x 1.03 for steps 1-32; long-term D_stsp/D_H/kl_rg vs raw Panda first, then vs IAAFT.

## Stage 4 (after Stage 3): seeds (>= 3), Lyapunov-time-matched horizons, non-chaotic and ETT, other base forecasters (Chronos).

## Gates
Stop and rethink if Stage 0 fails Q2 AND Stage 2 fails L1. Proceed to Stage 3 only if Stage 0 Q1+Q2 hold.
Confidence going in: Q1/Q2 medium-low; L1 low-medium; L2 medium.

## Update 2026-11-23 (after Stage 0 on A2): confirm-or-refute table, fixed before the next numbers
| Idea | Status | Confirmed if | Refuted if |
|---|---|---|---|
| Regression gives pointwise skill | supported at h32 in-system on A1/A3 vs zero-shot Panda | matches Panda on A2 too and survives the long rollout (L2) | loses to Panda at h128 or after chaining, or edge vanishes on unseen systems |
| Denoising/surrogate gives distribution | NOT supported yet | an arm beats IAAFT-of-context on D_stsp, D_H, kl_rg together (L1) | denoiser no better than regression+projection (L3) |
| Train on Panda-grade forecasts (nets learn to correct forecast toward truth) | untested; plausible diagnosis of the 4x harm | Panda-conditioned MAE within 1.03 x Panda | still adds error or over-trusts Panda on unseen systems |
| IAAFT-started denoising | prior null with the old net | improves distribution metrics with context-using nets | same null |
| Regression + denoising combined | untested | hybrid beats each part on its own metric | each part alone is as good |

## Stage 0b (new): Panda-forecast training on A2, A3 (seed 0, 4000 steps)
Cache 6000 Panda forecasts per system on training windows; train on a mixture: Panda 50% of rows, rest none/hold/AR/corrupt/shifted. Two forms: PFREG (L1 regression of the residual y - forecast) and PFRES (residual denoiser, W2 noise). Readouts: deterministic mean (PFREG output; PFRES D(x=0, sigma=20)) and, for PFRES, the 5-sample mean. Checkpoints saved.
- Pre-stated: Q2' Panda-cond mean readout / Panda MAE <= 1.03 at h32 on A2 and A3 (do-no-harm); Q3' <= 0.95 (gain); Q1' ar_shuf/ar >= 1.05 and panda_shuf/panda >= 1.05 (forecast used).
- Caveat: Panda's forecasts on training windows may be unrepresentatively good if Panda saw these systems in its own training (unchecked); a net trained this way may over-trust Panda on unseen systems -> check on dev systems before any claim.
