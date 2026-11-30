# Panda vs Panda + corrector -- results

NND = distance to the real attractor / same for independent real chunks (real = 1.0); std = amplitude ratio (real = 1.0); MAE in normalised units. Late = chunks 3-6.

| system | arm | MAE c1 | MAE c2 | MAE late | NND late | std late | MMD2 late | LSD late | applied |
|---|---|---|---|---|---|---|---|---|---|
| halvorsen | none | 0.068 | 0.099 | 0.351 | 50.42 | 0.86 | 0.0148 | 1.49 |  |
| halvorsen | tweedie@0.3 | 0.032 | 0.050 | 0.084 | 11.99 | 0.98 | 0.0016 | 0.49 |  |
| halvorsen | ode@0.6 | 0.016 | 0.021 | 0.030 | 2.74 | 1.00 | 0.0003 | 0.21 |  |
| halvorsen | sde@0.3 | 0.021 | 0.029 | 0.040 | 5.01 | 1.00 | 0.0005 | 0.61 |  |
| halvorsen | lowpass@24 | 0.130 | 0.328 | 0.850 | 175.96 | 0.19 | 0.3943 | 3.75 |  |
| halvorsen | tweedie@2.0 | 0.198 | 0.239 | 0.285 | 88.81 | 1.10 | 0.0112 | 0.36 |  |
| halvorsen | ode@2.0 | 0.015 | 0.019 | 0.026 | 3.54 | 0.99 | 0.0004 | 0.21 |  |
| halvorsen | gated_res_ode | 0.016 | 0.021 | 0.030 | 2.74 | 1.00 | 0.0003 | 0.21 | 1.00 |
| halvorsen | paired | 0.071 | 0.149 | 0.476 | 74.73 | 0.80 | 0.0169 | 1.35 |  |
| halvorsen | gen_ode | 0.048 | 0.063 | 0.088 | 25.41 | 0.92 | 0.0063 | 0.66 |  |
| halvorsen | proj_nn | 0.048 | 0.076 | 0.150 | 0.00 | 1.01 | 0.0006 | 1.26 |  |
| halvorsen | oracle_none | 0.068 | 0.066 | 0.065 | 15.80 | 1.02 | 0.0016 | 1.35 |  |
| halvorsen | real chunks | - | - | - | 1.02 | 1.00 | 0.0002 | 0.15 | |
| thomas | none | 0.830 | 0.894 | 0.932 | 0.63 | 0.05 | 0.3582 | 4.47 |  |
| thomas | tweedie@0.3 | 0.821 | 0.875 | 0.926 | 0.60 | 0.07 | 0.3849 | 1.85 |  |
| thomas | ode@0.3 | 0.822 | 0.879 | 0.926 | 0.58 | 0.06 | 0.3934 | 1.99 |  |
| thomas | sde@0.3 | 0.817 | 0.897 | 0.938 | 0.71 | 0.14 | 0.3035 | 2.97 |  |
| thomas | lowpass@24 | 0.830 | 0.868 | 0.933 | 0.63 | 0.04 | 0.4060 | 2.61 |  |
| thomas | tweedie@2.0 | 0.795 | 0.924 | 0.933 | 1.16 | 0.24 | 0.2244 | 0.86 |  |
| thomas | ode@2.0 | 0.795 | 0.890 | 0.937 | 0.86 | 0.23 | 0.2816 | 0.95 |  |
| thomas | gated_res_ode | 0.822 | 0.878 | 0.928 | 0.58 | 0.05 | 0.3966 | 3.80 | 0.52 |
| thomas | paired | 0.852 | 0.907 | 0.922 | 0.71 | 0.14 | 0.3079 | 3.03 |  |
| thomas | gen_ode | 0.819 | 1.021 | 1.024 | 1.67 | 0.70 | 0.0378 | 0.80 |  |
| thomas | proj_nn | 0.829 | 0.892 | 0.933 | 0.00 | 0.05 | 0.3660 | 4.91 |  |
| thomas | oracle_none | 0.830 | 0.697 | 0.752 | 1.28 | 0.66 | 0.0509 | 2.67 |  |
| thomas | real chunks | - | - | - | 1.06 | 1.01 | 0.0021 | 0.18 | |

## P0/P1. Is there a fidelity problem to fix, and is it feedback or objective?

| system | Panda late NND | oracle late NND | feedback share | Panda late MMD2 | real MMD2 | P0 (NND>1.5 and MMD2>3x real) |
|---|---|---|---|---|---|---|
| halvorsen | 50.42 | 15.80 | 0.70 | 0.0148 | 0.0002 | True |
| thomas | 0.63 | 1.28 | -658075630.66 | 0.3582 | 0.0021 | False |

## P2. Validation-selected ODE corrector: fidelity gain without harm

| system | sigma0 | NND none | NND ode | reduction | p | p(Holm) | MAE c1-2 ratio | late MAE ratio | pass |
|---|---|---|---|---|---|---|---|---|---|
| halvorsen | 0.6 | 50.42 | 2.74 | 95% | 3.1e-05 | 6.1e-05 | 0.22 | 0.09 | True |
| thomas | 0.3 | 0.63 | 0.58 | 8% | 1.9e-01 | 1.9e-01 | 0.99 | 0.99 | False |

## P3. Synergy: Panda + corrector vs Panda alone vs corrector alone (generator)

| system | MAE c1-2: Panda / +ODE / generator | late NND: Panda / +ODE / generator | synergy (ODE best on both) |
|---|---|---|---|
| halvorsen | 0.083 / 0.019 / 0.056 | 50.42 / 2.74 / 25.41 | True |
| thomas | 0.862 / 0.850 / 0.920 | 0.63 / 0.58 / 1.67 | True |

## P4. Paired-regression corrector (trained on Panda's own rollouts)

| system | late NND: Panda / ODE / paired | reduction ODE | reduction paired | MAE c1-2: Panda / ODE / paired |
|---|---|---|---|---|
| halvorsen | 50.42 / 2.74 / 74.73 | 95% | -48% | 0.083 / 0.019 / 0.110 |
| thomas | 0.63 / 0.58 / 0.71 | 8% | -13% | 0.862 / 0.850 / 0.880 |

## P5. Gate

| system | AUROC Panda-vs-real (all chunks) | AUROC (late) | fraction corrected | gain kept | MAE ratio (gated/none) |
|---|---|---|---|---|---|
| halvorsen | 1.00 | 1.00 | 1.00 | 100% | 0.100 |
| thomas | 0.95 | 0.94 | 0.52 | 104% | 0.993 |

## P6. One-shot Tweedie vs sampling at large sigma0

| system | late NND tweedie | late NND ode | ratio | late MMD2 tweedie | late MMD2 ode |
|---|---|---|---|---|---|
| halvorsen | 88.81 | 3.54 | 25.11 | 0.0112 | 0.0004 |
| thomas | 1.16 | 0.86 | 1.34 | 0.2244 | 0.2816 |

## P7. Distortion-perception check (learned model, teacher-forced histories)

| system | r | ratio MSE(ODE sample)/MSE(posterior mean) by chunk 1..6 | Panda teacher-forced MSE / posterior-mean MSE (chunk 1) |
|---|---|---|---|
| halvorsen | None | 2.87 2.75 3.28 2.48 2.74 4.40 | 5.63 |
| thomas | None | 1.57 1.54 1.62 1.44 1.55 1.51 | 1.49 |

## Mechanical verdicts

* **P0**: {'halvorsen': True, 'thomas': False}
* **P2**: {'halvorsen': True, 'thomas': False}
* **P3**: {'halvorsen': True, 'thomas': True}
* **P5**: {'halvorsen': {'auroc': 1.0, 'kept': 1.0, 'frac': 1.0, 'mae_ratio': 0.09984037280082703}, 'thomas': {'auroc': 0.9513599537037036, 'kept': 1.0381437540054321, 'frac': 0.5208333134651184, 'mae_ratio': 0.9927980303764343}}
* **P6**: 2/2 systems with NND ratio >= 1.25