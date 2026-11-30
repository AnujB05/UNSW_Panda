# Cells G, H, I: Panda fine-tuning vs corrector, data scaling, paired CIs (run 2026-10-12)

Setup: PatchTSTForPrediction 21.35M params; "head" = head.projection.weight (128x512); "all" = every parameter. FT = 120 steps, batch 8, one-chunk MSE, lr 1e-4 (head) / 2e-5 (all), best state by held-out MSE on 15 trajectories (FT used 135, the corrector 150). sigma0 = 1.0 chosen for un-fine-tuned Panda. 16 test trajectories, 1 seed for G and I.

## Cell G point estimates (c1 / c1-2 MAE, late NND)
- lorenz: Panda .101/.280/1.51 | +ode .086/.212/1.10 | FT(head) .104/.288/1.69 | FT(all) .087/.275/1.53 | FT(all)+ode .073/.204/1.16
- rossler: Panda .133/.199/3.07 | +ode .104/.154/1.29 | FT(head) .112/.168/3.40 | FT(all) .060/.097/2.03 | FT(all)+ode .045/.068/1.19
- vdp: Panda .033/.048/106.8 | +ode .008/.009/1.57 | FT(head) .011/.016/23.0 | FT(all) .007/.008/6.29 | FT(all)+ode .008/.009/1.55

## Cell I: paired bootstrap, 95% CI over 16 test trajectories (positive = B better; "tie" = CI contains 0)
- Panda -> Panda+ode: lorenz c1 +.015 [.008,.022], c1-2 tie, NND +.40 [.11,.78]; rossler c1 +.028, c1-2 +.045, NND +1.78 [1.02,2.78]; vdp c1 +.025, NND +105 [92,120].
- Panda+ode -> FT(all): c1 tie on lorenz and vdp, FT better on rossler (+.044 [.025,.067], c1-2 +.057). Late NND: FT(all) WORSE than corrector in all three (-.43 [-.78,-.10], -.75 [-1.13,-.41], -4.7 [-5.7,-3.8]).
- FT(all) -> FT(all)+ode: NND better in all three (+.38, +.85, +4.7); c1 better on lorenz (+.014) and rossler (+.015); vdp c1 slightly worse (-.001 [-.002,-.000]), the error floor.
- Panda+ode -> FT(all)+ode: better only for rossler accuracy (c1 +.059, c1-2 +.086); ties elsewhere (NND ties in all three).
- Panda+ode -> FT(head): worse on NND everywhere; c1 worse on lorenz and vdp.
Caveats: many contrasts, no multiplicity correction; CIs cover test-trajectory sampling only; one training seed; FT not tuned; no multi-chunk rollout-loss FT yet.
Correction to the earlier note: "FT+corrector is best on almost every metric" holds for rossler accuracy only; on lorenz and vdp it is a tie with the corrector alone.

## Cell H: data scaling (corrector trained 4000 steps on n trajectories, 2 seeds; n=150 row is the main run with 10k steps and 1 seed, so the budget differs)
c1 MAE / late NND:
- lorenz: none .101/1.51 | n=5 .094/1.18 | n=15 .092/1.21 | n=50 .092/1.17 | n=150 .086/1.10
- rossler: none .133/3.07 | n=5 .113/1.22 | n=15 .113/1.36 | n=50 .113/1.34 | n=150 .104/1.29
- vdp: none .033/106.8 | n=5 .012/5.93 | n=15 .013/6.89 | n=50 .011/3.65 | n=150 .008/1.57
Pooled 48 test trajectories, Panda -> Panda+ode (main corrector): c1-2 MAE lorenz +.074 [.033,.117], rossler +.059 [.046,.072], vdp +.045 [.038,.052]; late MAE lorenz +.087 [.012,.166] (58% improved, marginal), rossler +.246 [.186,.311], vdp +.140 [.120,.161]; late NND +.46 [.23,.67], +1.89 [1.43,2.37], +103 [88,119].

## Reading (reviewer mode)
- Observed: feedback-degraded Panda is repaired in fidelity by the corrector in all three systems, with CIs excluding 0.
- Observed: fine-tuned Panda ties the corrector at c1 on lorenz/vdp and beats it on rossler; it does not close the fidelity gap in any system (CI excludes 0).
- Inference (medium-high): the corrector's accuracy gain is largely in-system information; its distinct contribution is fidelity; they are complementary on rossler.
- Observed: for lorenz and rossler, 5 trajectories already give most of the fidelity gain. Not so for vdp (NND 3.7-6.9 vs 1.57). Inference (medium-low): data is not the corrector's bottleneck at this scale for lorenz/rossler. Alternatives: low-dimensional object easy to fit; NND floor near 1.1-1.3; for vdp the 4000 vs 10000 step budget confound. Test: n=150 at 4000 steps, n<5.
- Untested: FT with multi-chunk rollout loss (fair retraining competitor); unconditional corrector on Panda; seeds.
Frozen-model setting: FT needs weight access; the corrector does not.
