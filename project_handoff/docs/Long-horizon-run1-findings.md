# Long-horizon gap check, run 1 (2026-11-10)

Notebook: long_horizon_gap_experiments.ipynb (v2.1). CPU run on the user's laptop, real Panda (GilpinLab/panda), 3584-step closed-loop rollouts (28 chunks x 128, context 512 normalised), 32 test trajectories per system, 3 corrector seeds (10k EDM steps each, per-system, real windows only), 150 training trajectories per system. Systems audited chaotic (Benettin): lorenz63 (lam 0.905), halvorsen14 (0.678), chen (2.015). Not yet run: rossler, lorenz_r40, sprott_b, fine-tuning arms (R5), Chronos, DynaMix, real data.
KL here is a Gaussian-kernel-mixture KL (sigma 0.3, unit-variance units); comparable between arms only, not to Panda's published KL.

## Observations (directly measured)
- Panda tail KL (last 2048 steps) vs real-data level: lorenz 17.0 vs 0.61; halvorsen 12.8 vs 0.07; chen 10.9 vs 0.31. Tail std ratio 0.16 / 0.06 / 0.27 (1 = real): near flat-line. Per-512-block KL jumps by ~1000-1300 steps then saturates (halvorsen 0.6 -> 6.4 -> 12.4 -> 12.8...). R1 passes.
- Panda + corrector (ODE, sigma0=1.0, mean of 3 seeds): tail KL 1.24 / 0.21 / 2.26; Hellinger 0.005 / 0.003 / 0.041; std ratio 0.80 / 0.86 / 0.72. Paired bootstrap CIs over trajectories exclude 0 on KL and Hellinger in all 3 systems. MAE (chunks 1-2) 0.19/0.35/0.32 vs 0.26/0.43/0.39 for Panda (-26%, -17%, -17%). VPT +0.6 Lyapunov times (CI excludes 0).
- Corrector still drifts with horizon: per-block KL lorenz 1.2 -> 3.1, chen 1.5 -> 3.8, halvorsen flat ~0.3.
- Corrector seed spread is large on chen (tail KL 3.22 / 1.62 / 1.93); small elsewhere.
- Corrector vs DynaBase (zero-shot, alpha tuned on validation; alpha=1.0 selected on lorenz and chen = grid edge) on tail KL: lorenz corrector better (-1.18 [-2.51,-0.29]); halvorsen tie (+0.007 [-0.05,+0.06]); chen DynaBase better (corrector +0.90 [+0.47,+1.38]). Hellinger: corrector better in all 3. NND: mixed. DynaBase copy ratio 0.6-0.95 (partial copying); parrot ~0.
- Corrector beats parrot (KL, Hellinger), Thermalizer-lite, rescale, and noise baselines on KL in 3/3 systems. Thermalizer-lite is my low-dimensional per-state adaptation and was nearly a no-op on lorenz (tracks Panda), so it is a weak stand-in for the real Thermalizer.
- Corrector applied only after chunk 4 (ode_late) is worse than from chunk 0 (lorenz KL 2.7 vs 1.2; chen 6.1 vs 3.2).
- Gate: fires on ~100% of Panda chunks (gate score ~0.13-0.22 vs real ~0.007), so it cannot show selectivity; the "AUC vs NND label" test gave 0.61/0.20/0.24, i.e. the gate is not usable as a selective trigger in this form.
- sigma0 selected at the top of the grid (1.0) in all systems; parrot E (12) and DynaBase alpha (1.0) also at grid edges on some systems.

## Open threats (not yet tested)
1. Panda-independence: at sigma0=1.0 the corrector may be mostly a history-conditioned generative model of the system, with Panda contributing little. Needs a corrector-alone arm (noise init, same history) at 3584 steps.
2. Protocol artifact: collapse may be partly caused by our 128-step re-feeding. Needs Panda's native single long call (prediction_length 3584).
3. Fine-tuning (R5), per-system data privilege (corrector trained on 150 trajectories of the test system; Panda is zero-shot).
4. Grid-edge tuning for corrector sigma0 and for parrot/DynaBase; seed variance not in the bootstrap CI.
5. Real data, other backbones, systems outside the audited list.

## Status of the claim
R1, R2 pass; R6 pass (MAE ratio 0.80); R3 mixed (DynaBase tie/loss on 2 of 3 on KL); R4 passes only vs a weak adaptation; R7 fails/uninformative; R5, R9 not run. Method claim: not established. Analysis claim (Panda flat-line collapse beyond ~1000 steps on chaotic ODEs; cheap copy baselines are strong): supported on 3 simulated systems.
