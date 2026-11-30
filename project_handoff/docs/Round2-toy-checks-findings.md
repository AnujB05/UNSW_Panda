# Round 2 toy checks (no Panda): conditioning, paired data, gate, Thomas/Halvorsen, run 2026-10-12

Numbers are from this sandbox. 16 test trajectories, 1 training seed, correctors trained 6000 steps (main Panda run: 10000), sigma0 fixed at 1.0 for every variant. Predictors: MLP and ridge trained on the same 150 trajectories. "c12" = MAE over chunks 1-2 (normalised). NND real = 1.0. Code: exp3_6.py, exp4_gate.py, exp5_thomas.py (toy_suite/exp36/).

## R2-A. What does the corrector need? (full = history + anchor h_last; nohist = anchor only; uncond = neither, plain prior over absolute chunks)
c12 / late NND per predictor:
- lorenz mlp: none .241/4.63 | full .159/1.29 | nohist .166/1.32 | uncond .192/1.36
- lorenz ridge: none .737/1.99 | full .721/2.48 | nohist .733/2.38 | uncond .762/2.39
- rossler mlp: none .053/433 | full .040/1.33 | nohist .046/1.17 | uncond .058/1.28
- rossler ridge: none .305/8.10 | full .217/2.92 | nohist .225/3.46 | uncond .254/2.83
- vdp mlp: none .005/3.07 | full .009/1.65 | nohist .011/1.99 | uncond .014/2.64
- vdp ridge: none .006/3.91 | full .009/1.73 | nohist .011/2.02 | uncond .014/2.75
Observed: on lorenz and rossler the unconditional corrector fixes fidelity about as well as the full one (rossler mlp NND 433 -> 1.28 vs 1.33). It keeps roughly 60% of the c12 gain where a gain exists (lorenz mlp 60%, rossler ridge 58%). On vdp it helps NND much less (2.64-2.75 vs 1.65-1.73) and every variant raises MAE of already-accurate predictors (error floor).
Observed: full model with history switched off at test, trained with 25% dropout, is fine on lorenz/rossler but NND 13 on vdp (worse than none).
Inference (medium): manifold-level repair accounts for most of the fidelity gain and a majority of the accuracy gain on these toy predictors; conditioning adds a smaller increment. Caveats: n=16, one seed; differences between full and nohist (0.007) are within noise; Panda was not tested with these variants. These predictors are in-system trained, so their gains cannot be explained by "the predictor lacked system data".

## R2-B. Paired baseline with more data (48 / 150 / 450 rollouts of the predictor, 6 chunks each)
c12 (none | ode | paired n48 / n150 / n450); std ratio of paired output in brackets (real 1.0):
- lorenz mlp: .241 | .159 | .592 / .561 / .532 (std .38/.21/.21)
- lorenz ridge: .737 | .721 | .781 / .775 / .750
- rossler mlp: .053 | .040 | .381 / .282 / .276 (late NND 72/23/35 vs 433 none)
- rossler ridge: .305 | .217 | .377 / .384 / .280
- vdp mlp: .005 | .009 | .008 / .007 / .007
- vdp ridge: .006 | .009 | .010 / .008 / .009
Observed: 9x more paired data helps a little but never approaches the unpaired ODE corrector (lorenz mlp .532 vs .159; rossler mlp .276 vs .040). The paired output stays amplitude-shrunk on lorenz (std .21). Caveat: the extra pairs are re-sampled segments of the same 150 trajectories, so diversity does not grow 9x.
Inference (medium-low): data scarcity does not explain the paired baseline's failure here. Alternatives: regression to the mean from MSE training, closed-loop compounding of a one-step regressor. Not isolated.

## R2-C. Gate on other error structures (fl = truth corrupted; correction = ODE sigma0 1)
Residual gate threshold = 95th percentile of real chunks. Perfect input flagged: lorenz 0.00, rossler 0.05, vdp 0.18. Correction on perfect input adds mean |error| 0.024 / 0.022 / 0.009.
Observed: errors of types smooth, amplitude damping toward last value, speed error (eps >= 0.05), time shift, and white noise are flagged 95-100% once mean |error| >= ~0.04 (vdp: >= 0.016), and the correction helps there (benefit positive, helped share 0.9-1.0). Below that, e.g. smooth/white 0.02, the correction hurts (helped 15-18%) in lorenz/rossler; in rossler the gate flags 81-100% there (slightly too sensitive).
Spearman(residual score, true error): lorenz smooth .97, damp .88, speed .94, shift .76, white .99; rossler .97, .92, .92, .80, .99; vdp .94, .21, .35, .11, .99 (vdp saturates: it flags everything but cannot rank).
Inference (medium): on-manifold errors (speed, shift) are detected, most plausibly because the corrector conditions on history, so the score measures history consistency, not only manifold membership. Not tested with history off.
Correction to the earlier note: the Thomas flat-line miss (gate fires on 52% of Panda chunks) is NOT a general blind spot; with a well-trained corrector, damped and time-shifted chunks are caught. It is specific to the Thomas corrector, which itself had no forecasting skill.

## R2-D. Thomas and Halvorsen
- Benettin lambda1 (16 ICs): thomas b=0.18: 0.0366 (sd 0.0077); lorenz sanity check 0.905 (matches 0.906); halvorsen a=1.89: -0.0000 (sd 0.0009). Halvorsen scan: a=1.27 -> 0.76, a=1.4 -> 0.72, a=1.5 -> 0.17, a=1.7 -> 0.002.
- So our "halvorsen" (a=1.89) is NOT chaotic. The earlier Halvorsen result (Panda NND 50 -> 2.7) is a non-chaotic periodic system, like vdp, and the `chaotic=` flag in cell E was wrong. The chaotic setting is a=1.4.
- Thomas dominant period 42.9 time units. Chunk-1 MAE with true history, persistence / kNN / MLP: dt 0.1 (r=0.47, 429 samples/cycle): .805/.142/.141; dt 0.25 (r=1.17): 1.082/.534/.433; dt 0.5 (r=2.35, 86 samples/cycle): 1.046/.372/.373; dt 1.0 (r=4.69): 1.176/.556/.557.
- Panda at dt 0.5: c1 MAE 0.83 vs 0.37 for kNN/MLP. So Thomas at dt 0.5 is predictable and Panda has no skill there. Whether this is a real Panda failure or a sampling mismatch is open: the Panda paper standardises integration timescales via Lyapunov exponent and fractal dimension and does not report points per cycle; Halvorsen/Thomas are not named in it (135 base systems, 20 held out).
- Next: Panda-only dt sweep on Thomas (0.1, 0.25, 0.5, 1.0), c1 MAE vs kNN.
