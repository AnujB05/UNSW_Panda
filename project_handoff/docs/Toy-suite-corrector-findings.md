# Toy-suite findings (Panda-free), pre-registered in PREREG_toy_suite_v1.md (+ Addendum A)

Scope: 9 configs, MLP predictor (+ ridge, kNN, truth controls on lorenz63@0.01 and rossler@0.05), 64 test trajectories each, closed loop 6x128. Synthetic systems, one corrector architecture. Nothing here is about Panda.
Lorenz-63 at rho=28 is used; the old rho=10 "Lorenz" is non-chaotic (lambda1 = -0.5955).

## Verdicts (mechanical, as registered)
| | Result | Verdict |
|---|---|---|
| T1 regime | chaotic > controls: no (vdp MLP late NND 3.0 > lorenz@0.005 1.8); Spearman(r, NND) = 0.20 | **Falsified** |
| T2 Tweedie vs ODE at sigma0=2 | 4/6 chaotic configs (needs 5/6). Rossler: 9x worse for Tweedie. Lorenz dt 0.02/0.04: MMD ratio ~1 | **Falsified by rule** (strong in Rossler, weak in high-r Lorenz) |
| T3 fidelity gain w/o harm | NND down 45-100% in 5/6; lorenz@0.04 only 24% (misses 25%); no MAE harm in 6/6 | **Holds** (rule: fails in 1 < 2) |
| T4 SDE beats ODE (Lachlan) | SDE slope smaller in 2/6, CI excludes 0 in 0; SDE worse in Rossler | **Falsified** |
| T5 paired regression worse | paired48 >= 1.5x ODE NND in 5/6; paired1000 still 1.4-75x | **Holds** (lorenz@0.04: tie) |
| T6 agnostic / do-no-harm | MLP and Rossler-ridge: yes. Lorenz-ridge NND got WORSE (-39%). kNN: small change | **Mixed** |
| T7 gate | AUROC 1.00 chaotic, BUT gate fires on ~100% of predictor chunks (trivial), kNN corrected 41-79% | **Holds on AUROC; do-no-harm not shown** |
| T8 distortion-perception | ratios 1.42-1.71, in [1, 2.3]; not monotone in r (rho_s 0.20); 1.58 at r=4.64 | **Falsified by rule (monotone, >=1.6)** |

## What the data shows
* Rossler@0.05: uncorrected MLP diverges (median late NND 6.7, mean 1338). ODE corrector: NND 0.96 (real = ~1.0), late MAE 16.4 -> 0.20.
* Lorenz r in {0.58, 1.16, 2.32}: ODE cuts late NND 45-70% and chunk 1-2 MAE up to 50%; at r=4.64 gain shrinks to 24% NND and ~0% MAE.
* The corrector is a poor forecaster itself (teacher-forced posterior-mean MSE 0.58 vs MLP 0.025 at r=1.16), so the early MAE gain is NOT the corrector being a better predictor; it appears only when the MLP is fed its own outputs.
* Linear controls (low-pass, Wiener) do not reproduce the gain (e.g. lorenz@0.01 NND 4.19 / 3.47 vs 1.45): not just filtering.
* Generator-only (sigma0=8) is worse than predictor+corrector in MAE everywhere; NND is comparable-to-worse.
* Truth predictor: ODE changes MAE from 0 to 0.03 (small harm if not gated); gated changes 0.003-0.005.

## Alternative explanations / caveats (not resolved)
1. Metric circularity: NND/MMD are measured against the same attractor family the corrector learned. proj_nn (lookup) reaches NND 0 trivially and does not fix MAE, which shows fidelity and accuracy are separable here.
2. Confound of r with sampling resolution in the dt sweep. A rho-sweep would separate them.
3. T1 failure is partly the vdp MLP being a poor limit-cycle forecaster with a very tight reference (NND sensitive); torus is fine. Nothing here says chaos is required; the regime hypothesis is not supported as stated.
4. T8 ratio ~1.6-1.7 < 2: either the learned sampler is under-dispersed, the mean estimate over-dispersed, or model error; not distinguishable from these data.
5. langevin2well (D=1, delay-embedded metric): NND < 1 for an uncorrected predictor and gate AUROC 0.00 indicate the metric is unreliable there; treat as uninformative.
6. The gate threshold (95th pct of real residual) is so low that predictor chunks are essentially always flagged; the gate needs a harder benchmark (near-correct predictor) to show selectivity.
7. Lorenz-ridge getting worse after correction shows sigma0 and corrector are not predictor-agnostic without per-predictor tuning (val-selected sigma0 for ridge was 0.1; strict transfer used 1.0).

## Confidence
* Corrector repairs diverging/rough MLP rollouts in Rossler and moderate-r Lorenz: **high** (large effects, p < 1e-9, linear controls fail).
* Mechanism = projection onto the learned attractor: **medium** (consistent with linear-control and lookup comparisons, no direct ablation of conditioning).
* ODE better than SDE: **medium** (consistent across 6 configs but one corrector, one noise schedule; SDE roughness fixes were post-hoc after v0).
* Panda will show the same: **unknown** (P0 may be falsified).

## Next
Run panda_corrector_experiments.ipynb (QUICK=True first, then False) on a GPU/CPU with Panda; pre-registered in PREREG_panda_v3.md. Stub end-to-end test passed.
