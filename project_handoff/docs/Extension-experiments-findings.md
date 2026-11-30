# Extension experiments on Panda + corrector (Exp 1-5), run 2026-10-12

Setup: same kernel as the main Panda run. 16 test trajectories, 1 seed, 10k EDM steps, sigma0 from validation. Systems: lorenz63, rossler, vdp (main run); halvorsen, thomas (cell E). Normalised units. NND real = 1.0.
Corrections added later the same day (see Round2-toy-checks-findings.md): our "halvorsen" (a=1.89) has lambda1 = 0, so it is NOT chaotic; the gate flat-line "blind spot" is specific to the Thomas corrector, not general.

## Exp 1. History ON vs OFF (OFF still passes h_last)
Observed, share of the ON gain kept when history is OFF:
- lorenz63: late NND 44% (1.51 -> ON 1.10, OFF 1.33); c1-2 MAE 71%
- rossler: late NND 93% (3.07 -> 1.29 / 1.42); c1-2 MAE 80%
- vdp: late NND 98% (106.8 -> 1.57 / 3.86); c1-2 MAE 92%
Inference: the 32-sample history is not the main source of the gain. Not isolated: h_last (the anchor) is still given, so anchor vs system prior is not separated. No CIs (outputs only printed). Toy follow-up (R2-A) with no history and no anchor: on lorenz/rossler most of the fidelity gain and ~60% of the accuracy gain remain.

## Exp 2. Cross-system corrector (Panda rollouts)
- lorenz63 target, rossler corrector: c1 MAE 0.354 (none 0.101), late NND 6.23 (none 1.51)
- rossler target, lorenz corrector: c1 MAE 0.357 (none 0.133), late NND 13.3 (none 3.07)
Observed: a wrong-system corrector is much worse than no correction. The gain is system-specific. Generic attractor regularity is not sufficient.

## Exp 3. System-trained baselines on the same 150 trajectories (chunk-1 MAE, true history)
- lorenz63: Panda 0.101, mlp 0.093, knn 0.229, ridge 0.637; Panda+ode 0.086, mlp+ode 0.061
- rossler: Panda 0.133, mlp 0.026, knn 0.035, ridge 0.249; Panda+ode 0.104, mlp+ode 0.026
- vdp: Panda 0.033, mlp 0.002, knn 0.000, ridge 0.004; Panda+ode 0.008, others+ode 0.008
Observed: any in-system predictor matches or beats Panda+ode at c1 on rossler and vdp. Panda's zero-shot status confounds the accuracy gain.
Observed: the corrector repairs fidelity for other predictors too. mlp rossler late NND 400 -> 1.13; mlp lorenz 4.63 -> 1.15; ridge vdp 3.91 -> 1.56. Post-correction vdp NND is about 1.5 for every predictor.
Observed: on vdp, ode raises c1 MAE of ridge/knn/mlp from 0.000-0.004 to 0.008, so the corrector adds an error floor and hurts good predictors.

## Exp 4. Cell E systems (ID/OOD status for Panda NOT verified; not named in the Panda paper)
- halvorsen (a=1.89, dt 0.04): NOT chaotic (lambda1 = 0). Panda late NND 50.4 (oracle 15.8). ode@0.6: NND 2.74, c1-2 MAE ratio 0.22, late MAE 0.351 -> 0.030. P2 passes. Same pattern as vdp: a result on a non-chaotic periodic system.
- thomas (b=0.18, dt 0.5): lambda1 = 0.037, weakly chaotic; r = 2.35 Lyapunov times per chunk; kNN/MLP reach c1 MAE 0.37, Panda 0.83, so Panda has no skill although the system is predictable. Panda std late 0.05 (flat-lines), MMD2 0.358 vs real 0.002. Corrector gives nothing (NND 0.63 -> 0.58, P2 fails). NND is below 1 despite collapse, so NND is blind to this failure. Gate fires on 52% of chunks (AUROC 0.95). Only large sigma0 restores amplitude (ode@2.0 std 0.23, gen_ode 0.70) and then MAE does not improve. The Thomas corrector itself has no forecasting skill (gen_ode c1 0.82).
- Open: sampling-resolution match to Panda's training (Panda paper standardises timescale by Lyapunov exponent and fractal dimension).
- Analysis bugs: P0 "feedback share" for thomas is -6.6e8 (division by near-zero); P3 "True" on thomas is vacuous.

## Exp 5. Gate with controlled smooth errors (no Panda)
Spearman(gate score, error): lorenz 0.98, rossler 0.98, vdp 0.93. Flagged on perfect chunks: 0.00 / 0.07 / 0.16 (nominal 0.05). Correction on perfect input adds error about 0.021 / 0.019 / 0.008. Break-even error RMS about 0.03-0.05 (lorenz, rossler), below 0.02 (vdp). Panda c1 errors (0.10 / 0.13 / 0.03) are above break-even, so a 100% fire rate in the main run is expected, not a gate defect. Other error structures: see Round2-toy-checks-findings.md (R2-C).

## Bottom line
- Supported (medium-high): in-system corrector repairs fidelity for several predictors, including diverging system-trained ones.
- Partly supported (medium): much of the repair is manifold-level (unconditional corrector keeps most fidelity gain on lorenz/rossler toy predictors). Not tested with Panda.
- Not supported: accuracy gain on Panda as pure manifold repair or as more than in-system data. Gain needs in-system data and is dominated by system-trained baselines at c1.
- Not supported: generalisation across systems. Wrong-system correctors hurt.
- Failure modes: collapsed predictor out of reach at small sigma0; added error floor on good predictors.
- Next: Panda fine-tuned on the same 150 trajectories vs Panda+corrector (cell G); data-scaling and 48-trajectory CIs (cell H); Panda dt sweep on Thomas; unconditional corrector on Panda; fix P0/P3/P5 analysis bugs.
