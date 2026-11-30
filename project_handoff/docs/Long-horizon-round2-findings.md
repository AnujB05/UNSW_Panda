# Long-horizon gap: round 2 + CPU round 3 findings (2026-11-11)

Setup: frozen Panda, chunked closed-loop rollouts (L=128, 28 chunks = 3584 steps), corrector = EDM denoiser in DCT basis trained on 150 real trajectories of the TARGET system, probability-flow ODE, 3 corrector seeds, 32 test trajectories, 1 fine-tuning seed. Metrics: tail KL (last 2048 steps, sigma 0.3, comparable between arms only), Hellinger^2 of PSD, tail std ratio, VPT (Lyapunov times), MAE chunks 1-2. CIs are paired bootstrap over test trajectories (corrector seed variance NOT in CIs).
Systems: lorenz63, halvorsen14, chen (round 2) + rossler, lorenz_r40, sprott_b (CPU queue, 2 h each).

## Observations (directly measured)
- O1. Panda collapses on 6/6 chaotic systems. Tail KL 4.0-17.0 vs real-data floor 0.04-1.7; tail std ratio 0.06-0.63. Rossler is the mildest (KL 3.98, std ratio 0.63; its 3584 steps are only 12.6 Lyapunov times vs 32-36 for lorenz_r40 and sprott_b).
- O2. One native long call (no chunking) gives the same collapse (C1: tail KL within ~3% of chunked loop on all 6).
- O3. Corrector (own-system, sigma0 validation-selected) lowers tail KL on 6/6 with CIs excluding 0: e.g. 17.0->1.0 (lorenz63), 12.8->0.08 (halvorsen14), 10.9->1.9 (chen), 4.0->0.35 (rossler), 14.8->2.1 (lorenz_r40), 12.9->1.7 (sprott_b). It also lowers MAE (mean ratio 0.77) and raises VPT by about 0.3-0.6 Lyapunov times.
- O4. Trivial fixes fail: per-chunk std rescale, tuned white noise, Thermalizer-lite all worse than corrector on 6/6.
- O5. Gate score separates Panda chunks from real chunks (AUC ~1) but does not track off-attractor distance (R7 AUC 0.2-0.75) and fires on ~100% of Panda chunks. It detects "model-generated", not "collapsed".
- O6. Decomposition (6 systems), tail KL from-start / cor_alone / late1 / late8: lorenz63 1.00/3.18/1.13/1.68; halvorsen14 0.077/0.56/0.064/0.089; chen 1.90/2.03/2.50/4.42; rossler 0.35/0.79/0.35/0.86; lorenz_r40 2.06/4.61/2.33/3.95; sprott_b 1.68/6.22/1.68/3.40. Feeding persistence or time-shuffled Panda output makes MAE ~0.8-0.97 and VPT 0.2-0.6 (Panda's forecast carries accuracy information). Panda-free start (cor_alone) is worse on tail KL on 5/6 (tie on chen). late8 is worse on 5/6 and about equal on halvorsen14 (0.089 vs 0.077). late1 is close to from-start (chen 2.50 vs 1.90 is the largest gap).
- O7. Cross-system corrector (trained on the other two of the first three systems, no system id): partial KL help on lorenz63 and chen, none on halvorsen14, much worse than own-system, destroys accuracy.
- O8. Equal-data fine-tuning of Panda (all parameters, two-chunk unrolled MSE, 600 steps, bs 8, lr 5e-5, best-on-validation incl. step 0; NO distribution term; 1 seed; 3 systems):
  - lorenz63: validation never improved over step 0 (best_step 0), so this arm is effectively base Panda. Per-trajectory tail KL differs from run-1 Panda by up to 12.9 on single trajectories while means are 18.7 vs 17.0; tiny numerical differences amplified by chaos is the likely explanation (medium confidence). Treat lorenz63 R5 as uninformative.
  - halvorsen14 (val 0.82->0.49) and chen (val 1.41->0.85): short-horizon accuracy improves (MAE12 0.427->0.347, 0.388->0.278; VPT 1.45->1.53, 1.67->2.02) but the tail still collapses (KL 9.2 and 7.6, std ratio 0.23 and 0.38).
  - Fine-tuned Panda alone vs corrector: corrector better on tail KL (dKL -17.7, -9.1, -5.7, CIs exclude 0); MAE ties (CI includes 0).
  - Fine-tuned Panda + corrector vs corrector alone: tail KL tie (CIs include 0); MAE better with fine-tuning on halvorsen14 (corrector-minus-arm +0.079 [+0.020,+0.137]) and chen (+0.084 [+0.010,+0.170]), tie on lorenz63.
- O9. Horizon drift (figure, run-1 sigma0=1.0 arm): corrector KL per 512-step block rises with horizon on lorenz63, chen and sprott_b (e.g. chen about 1.7 -> 3.7); flat on halvorsen14. So "repaired" is slower decay, not stationarity.
- O10. sigma0 sweep: tail KL falls with sigma0 and is still falling at 3.0 on lorenz63, halvorsen14, sprott_b; MAE is U-shaped on several systems (min near sigma0 1-2, rises at 3.0).

## Empirical patterns
- P-a. Fine-tuning and the corrector fix different things in these runs: fine-tuning improves short-horizon accuracy, the corrector restores attractor statistics, and the combination gets both (VPT 2.4 on all three systems, tail KL at the corrector level).
- P-b. Correction seems to need to be active early (late8 worse on 5/6; start at chunk 1 vs 0 about equal).
- P-c. sigma0 selected at the top of the grid on 4/6 systems (3.0 on lorenz63, halvorsen14, rossler, sprott_b; 2.0 on chen, lorenz_r40). Grid edge unexplored.

## Baseline caveats (important for any claim of "beats DynaBase/parrot")
- DynaBase with validation-selected alpha > 1 diverges on some systems (tail KL 1.0e6 rossler default, 1790 rossler wide, 85.7 lorenz_r40; chen outlier from alpha 0.99 gives 13.0). At alpha=1.0 the original DynaBase gets 2.4 (lorenz63), 0.20 (halvorsen14), 1.36 (chen), which beats the corrector on chen (1.9) and is within noise on halvorsen14. The auto-tally "corrector beats DynaBase 5/0/1 of 6" is therefore inflated by baseline tuning instability and must not be quoted. A test-set best-of-grid oracle for DynaBase and parrot is being re-run (earlier job was lost with the container).
- Parrot (E up to 32) ties the corrector on rossler (0.41 vs 0.35; near-periodic dynamics) and on chen (1.88 vs 1.90).
- Corrector is trained on 150 target-system trajectories (~675k samples); DynaBase/parrot see only the 512-sample context. Privilege asymmetry is unresolved.
- Missing baseline: a model trained from scratch on the same 150 trajectories without Panda (the closest is persist+ode, which is poor, but an in-system autoregressive forecaster is the obvious reviewer request).

## Hypotheses (not established)
1. Collapse comes from MSE-style training, which rewards mean prediction under chaos (authors' own explanation in App. M; our MSE-only fine-tune did not fix it, consistent but not causal).
2. A distribution-aware fine-tune (MMD arm, implemented as panda_ft2mmd) or longer unrolls could close the fidelity gap. Not tested (CPU time).
3. Panda's early output acts as an on-manifold initial condition for the corrector, explaining why cor_alone and late8 are worse. Alternatives: low-frequency shape carry-over; history anchor; sigma0 mismatch (cor_alone uses sigma 5, not the selected sigma0). Not isolated.
4. Large sigma0 discards Panda's information (MAE rises at 3.0). Alternative: added sampling noise at short range. Not isolated.

## Claim status
- Panda collapses at long horizon on chaotic ODEs, not a chunking artifact: HIGH confidence (6 systems, 3 diagnostics).
- A same-system learned prior restores tail statistics and slightly improves accuracy: HIGH for the effect in this setup, MEDIUM that it is more than "a generator trained on the target system" because the from-scratch baseline is missing.
- Equal-data MSE fine-tuning does not fix the tail: LOW-MEDIUM (3 systems, one of which is a null; no distribution-aware arm; 1 seed).
- Corrector beats DynaBase: UNRESOLVED (baseline instability).
- Generalises across systems: NOT SUPPORTED (cross-system test negative).
- Real data, other backbones: NOT TESTED.

## Next experiments (ranked by how much they change the conclusion)
1. Distribution-aware fine-tune (panda_ft2mmd), plus a from-scratch in-system forecaster on the same 150 trajectories.
2. DynaBase/parrot oracle best-of-grid on all 6 systems (re-running).
3. sigma0 grid extension beyond 3.0; sigma0 chosen per chunk; rollouts beyond 3584 steps.
4. Multi-system prior with system conditioning (zero-shot test) if the goal is a generalisation claim.
5. Real data and another backbone.

## Presentation
flora_deck_v2.tex (19 slides) updated 2026-11-11 with slides 14-17 (long horizon, decomposition, fine-tuning, baselines), plus updated Experiments, Conclusions and Next steps.
