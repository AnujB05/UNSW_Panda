# Follow-up checks on the toy suite (exploratory; run after the pre-registered suite)

All use the same MLP predictor family, synthetic systems, one corrector architecture. None of this is about Panda.

## 1. Is the gain a product of r, or of sampling resolution? (Lorenz rho sweep at matched r)
Lorenz rho = 28 / 40 / 60 (lambda 0.906 / 1.143 / 1.415) with dt chosen so r = lambda*128*dt matches (about 1.17 and 2.34). Same data protocol, 64 test trajectories, 1 seed.

| r | system | late NND none -> ODE | MAE c1-2 none -> ODE | late MAE none -> ODE |
|---|---|---|---|---|
| 1.17 | rho 28 | 4.90 -> 1.45 | 0.210 -> 0.104 | 0.99 -> 0.74 |
| 1.17 | rho 40 | 2.76 -> 0.94 | 0.243 -> 0.160 | 1.03 -> 0.86 |
| 1.18 | rho 60 | 6.82 -> 1.25 | 0.234 -> 0.148 | 1.07 -> 0.79 |
| 2.32-2.35 | rho 28 | 3.13 -> 1.21 | 0.507 -> 0.407 | 1.01 -> 0.94 |
| 2.34 | rho 40 | 2.15 -> 1.01 | 0.497 -> 0.419 | 0.98 -> 0.94 |
| 2.35 | rho 60 | 5.17 -> 1.53 | 0.497 -> 0.389 | 0.98 -> 0.93 |

* Observed: at matched r the corrector's relative gain is similar across rho (NND falls 2.9x to 5.5x at r=1.17; MAE c1-2 falls 34-50%). The UNCORRECTED drift is not set by r alone (late NND 2.8 to 6.8 at the same r).
* Not tested: r far beyond 2.4 with other systems; only three rho values. Medium confidence that the corrector's benefit tracks r rather than sampling resolution; low confidence about what sets the uncorrected drift.

## 2. Training-seed variability (lorenz63@0.01, rossler@0.05; seeds 0, 1, 2 change training data, MLP init, corrector init; test set fixed)
* Lorenz: late NND (median) none 2.93 / 2.74 / 2.86 -> ODE 0.96 / 0.97 / 0.95. MAE c1-2 0.210 / 0.223 / 0.244 -> 0.104 / 0.172 / 0.160. Validation-selected sigma0 varies (1.0, 4.0, 4.0).
* Rossler: late NND (mean) 1338 / 1248 / 1078 -> 0.96 / 0.97 / 0.97; late MAE 16.4 / 14.8 / 13.1 -> 0.20 / 0.21 / 0.18.
* Paired-regression baseline stays much worse (Lorenz 3.5 to 4.4; Rossler 43, 52, 5993).
* Observed: the headline effect is stable over 3 training seeds. The size of the Lorenz MAE gain varies (0.104 to 0.172). High confidence for the direction, medium for magnitudes (3 seeds, 2 systems).

## 3. Is the gate selective? (teacher-forced histories, true chunk + low-frequency noise of known size; threshold = 95th percentile of real-chunk residual)
* Perfect chunks: flagged 5% (the calibrated rate); real held-out chunks 5%.
* Flag rate rises with error: Lorenz@0.01 14.6% at noise RMS 0.02 (=0.016 MAE), 100% at 0.05 and above; Rossler flags 94.5% already at 0.02; Lorenz@0.02 flags 97% at 0.05.
* Score vs true error: Spearman 0.97 (Lorenz@0.01), 0.98 (Rossler), 0.97 (Lorenz@0.02).
* The ODE correction only helps once error exceeds about 0.05 to 0.2 (Lorenz@0.02: benefit negative until noise 0.2, i.e. correction HURTS moderately wrong chunks there), so the gate threshold flags some chunks the corrector would make worse.
* Caveat: errors here are smooth, low-frequency perturbations of the truth, a different error type than MLP rollouts. Medium confidence that the gate is a usable error detector; it does not tell us when correcting is beneficial.

## 4. Independent (non-circular) metric: ODE residual of the generated trajectories
Relative residual ||dx/dt - f(x)|| / ||f(x)|| by central differences in physical units (uses the known equations; independent of the reference set and of the corrector). Chunk 1 to 6:

| | none | ODE corrector | low-pass | real |
|---|---|---|---|---|
| Lorenz@0.01 | 0.29 0.66 0.97 1.13 1.20 1.20 | 0.07 0.14 0.18 0.22 0.28 0.31 | 0.18 0.46 0.70 0.88 1.01 1.03 | 0.002 |
| Rossler@0.05 | 0.25 0.46 0.71 0.87 1.05 1.19 | 0.07 0.09 0.10 0.10 0.11 0.12 | 0.16 0.28 0.48 0.68 0.85 1.00 | 0.0004 |
| Lorenz@0.02 | 0.37 1.05 1.11 1.13 1.15 1.12 | 0.21 0.34 0.41 0.47 0.50 0.53 | 0.33 0.95 1.04 1.09 1.08 1.08 | 0.007 |

* Observed: the corrector reduces local dynamical inconsistency 3.8x (Lorenz@0.01 chunk 6), 10x (Rossler), 2x (Lorenz@0.02), consistently with the NND result; low-pass filtering does not. This removes the circularity worry for the direction of the effect.
* Also observed: corrected outputs remain 40 to 300 times above the real-data floor, so they are closer to the attractor but not exact solutions. The residual does not detect phase errors by construction.

## 5. Amortization v2: pool of 6 (lorenz 0.005/0.01/0.04, rossler 0.05, torus, thomas), held-out: lorenz63@0.02, rossler@0.1, halvorsen (unseen family)
Late NND (real = 1), sigma0 fixed to the specialist's choice (1.0 for halvorsen, unselected). n = trajectories used to adapt.

| system | none | specialist | zero-shot | emb | film | lora | full | scratch |
|---|---|---|---|---|---|---|---|---|
| lorenz@0.02 n=1 | 3.13 | 1.21 | 1.39 | 3.90 | 2.46 | 2.05 | 1.33 | 1.27 |
| lorenz@0.02 n=3 | | | | 3.77 | 2.57 | 2.09 | 1.18 | 1.11 |
| rossler@0.1 n=1 | 3.86 | 0.95 | 17.9 | 17.7 | 5.20 | 2.30 | 1.12 | 0.91 |
| rossler@0.1 n=3 | | | | 18.1 | 5.10 | 2.23 | 1.05 | 0.94 |
| halvorsen n=1 | 3.76 | 5.71 | 186 | 108 | 57.0 | 15.3 | 7.98 | 3.97 |
| halvorsen n=3 | | | | 108 | 58.2 | 17.1 | 8.52 | 4.59 |

In-pool: shared vs specialist late NND: lorenz@0.005 0.96 vs 1.00; @0.01 1.60 vs 1.45; @0.04 2.99 vs 2.25 (specialist also weak); rossler 1.16 vs 0.96; torus 1.07 vs 0.99; thomas shared 1.38 vs none 1.76.

* Observed: (a) joint training costs a little in-pool (largest: rossler 0.96 -> 1.16, lorenz@0.01 1.45 -> 1.60). (b) Adaptation quality is ordered full > lora > film > emb in all three held-out systems. (c) Even with full fine-tuning the shared backbone is never better than training from scratch on the same 1 to 3 trajectories. (d) On the unseen family (halvorsen) zero-shot is catastrophic (NND 186) and no adapter matches scratch.
* The halvorsen MLP is already accurate (MAE 0.008 c1-2), and even the specialist corrector makes it worse (MAE 0.008 -> 0.02, NND 3.4 -> 3.7 median). An ungated corrector can harm a good predictor; this is the case the gate exists for. Not tested here with gating.
* Verdict: the "shared model plus small additions per system" claim is NOT supported by these experiments (3 held-out systems, 1 seed, 1 pool). Confidence that this reflects the method rather than our setup: low-medium. Alternatives: (1) 1 to 3 trajectories already suffice for these low-dimensional systems, so there is no data-scarce regime for transfer to win; (2) the pool of 6 is too small or too heterogeneous for a shared representation; (3) a larger backbone or longer shared training could change the picture; (4) the adapter families are weak (only 8-dim embedding, rank-8 LoRA).

## Where this leaves the program
* Supported (stronger than before): real-data-only likelihood corrector repairs the rollouts of weak autoregressive forecasters on chaotic synthetic systems; effect survives 3 training seeds, matched-r rho variation, and an independent physics metric; paired regression and low-pass baselines do not match it.
* Not supported: amortization with small per-system additions; chaos as a necessary condition; SDE advantage.
* Open and decisive: Panda (and out-of-distribution systems for Panda).
