# Panda vs Panda + corrector: full run (QUICK=False; 16 test trajectories/system, 150 real training trajectories, 10k corrector steps, 1 seed)
Pre-registration: PREREG_panda_v3.md (written before any Panda number). Systems: lorenz63 (dt 0.01, r=1.16), rossler (dt 0.05), vdp (non-chaotic control). Panda = published GilpinLab/panda, time-first input convention (probe passed).

## Observations
* Panda alone, late-chunk distance to attractor (real = 1.0): lorenz 1.51, rossler 3.07, vdp 107. Teacher-forced Panda: 1.22, 1.63, 18.5. Spectral distance (LSD) of Panda outputs is high even when teacher-forced (2.2 to 2.6 vs 0.06 to 0.18 real).
* Panda + ODE corrector (sigma0 = 1.0, validation-selected; grid boundary): late NND 1.10 / 1.29 / 1.57; late MAE 0.947->0.835 (lorenz, CI includes 0), 0.508->0.340 (rossler), 0.167->0.015 (vdp). Improved in 14/16, 16/16, 16/16 trajectories (late NND).
* MAE chunk 1 improves too: lorenz 0.101->0.086 (13/16, p=6e-4), rossler 0.133->0.104 (16/16), vdp 0.033->0.008 (16/16).
* Idealised history-free projection (proj_nn, NND 0) does NOT improve MAE (lorenz 0.298 vs 0.280 none).
* Pre-registered rules: P0 holds (rossler), P1 holds (feedback share 0.57/0.70/0.83), P2 holds in all 3, P3 holds in all 3, P4 holds (paired worse by 2.5x/6x/42x), P5 AUROC 1.00 BUT gate fires on 100% of Panda chunks (vacuous), P6 holds (Tweedie at sigma0=2 worse by 1.9x/8.5x/77x), P7 in range (1.3 to 1.8; vdp up to 3.9).
* SDE gives no advantage (late MAE worse than ODE in all 3), consistent with the toy suite.

## What this does not establish (reviewer view)
1. System-specific information, not only manifold repair: the corrector is trained on 150 real trajectories of the exact test system; Panda is zero-shot. Because proj_nn does not reduce MAE but the corrector does, the accuracy gains come from the history-conditioned learned model. On vdp the corrector's posterior mean has lower MSE than teacher-forced Panda (ratio 3.5), and corrector-alone already beats Panda on early MAE. Alternative explanations: (a) the corrector acts as a system-adapted refiner; (b) Panda is out-of-distribution on vdp (unverified); (c) manifold repair, as hypothesised. Not isolated.
2. NND on vdp is hypersensitive (thin limit cycle); the 100x ratio is not a measure of how bad Panda is.
3. n=16, one training seed, sigma0 chosen at the edge of a 3-point grid.
4. The gate cannot be assessed here (flags everything).
5. Metric circularity not checked for Panda (physics residual not computed).

## Decisive next experiments
* history-off ablation (use_hist=False) and a cross-system corrector (train on A, apply to B) to separate (a) from (c);
* system-specific baselines on the same real data (kNN analog, small MLP, fine-tuned Panda);
* Panda-unseen systems (halvorsen, thomas) and real data;
* gate selectivity with controlled errors.
