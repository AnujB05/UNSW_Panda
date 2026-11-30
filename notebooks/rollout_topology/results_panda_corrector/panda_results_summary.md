# Panda vs Panda + corrector -- results

NND = distance to the real attractor / same for independent real chunks (real = 1.0); std = amplitude ratio (real = 1.0); MAE in normalised units. Late = chunks 3-6.

| system | arm | MAE c1 | MAE c2 | MAE late | NND late | std late | MMD2 late | LSD late | applied |
|---|---|---|---|---|---|---|---|---|---|
| lorenz63 | none | 0.101 | 0.459 | 0.947 | 1.51 | 0.75 | 0.0128 | 2.82 |  |
| lorenz63 | tweedie@0.6 | 0.093 | 0.381 | 0.956 | 1.20 | 0.87 | 0.0060 | 0.16 |  |
| lorenz63 | ode@1.0 | 0.086 | 0.337 | 0.835 | 1.10 | 0.90 | 0.0067 | 0.19 |  |
| lorenz63 | sde@1.0 | 0.123 | 0.471 | 0.963 | 1.13 | 0.97 | 0.0029 | 1.96 |  |
| lorenz63 | lowpass@24 | 0.100 | 0.521 | 0.952 | 1.91 | 0.66 | 0.0179 | 0.93 |  |
| lorenz63 | tweedie@2.0 | 0.127 | 0.452 | 0.921 | 2.21 | 0.89 | 0.0074 | 0.16 |  |
| lorenz63 | ode@2.0 | 0.090 | 0.359 | 0.832 | 1.15 | 0.90 | 0.0050 | 0.20 |  |
| lorenz63 | gated_res_ode | 0.086 | 0.337 | 0.835 | 1.10 | 0.90 | 0.0067 | 0.19 | 1.00 |
| lorenz63 | paired | 0.448 | 0.905 | 0.854 | 2.80 | 0.20 | 0.1785 | 4.27 |  |
| lorenz63 | gen_ode | 0.664 | 1.087 | 1.045 | 2.22 | 0.69 | 0.0166 | 2.19 |  |
| lorenz63 | proj_nn | 0.104 | 0.492 | 0.987 | 0.00 | 0.75 | 0.0163 | 3.69 |  |
| lorenz63 | oracle_none | 0.101 | 0.117 | 0.084 | 1.22 | 0.97 | 0.0060 | 2.64 |  |
| lorenz63 | real chunks | - | - | - | 1.06 | 0.98 | 0.0058 | 0.06 | |
| rossler | none | 0.133 | 0.265 | 0.508 | 3.07 | 0.93 | 0.0067 | 2.30 |  |
| rossler | tweedie@0.3 | 0.111 | 0.218 | 0.347 | 1.40 | 1.01 | 0.0047 | 0.53 |  |
| rossler | ode@1.0 | 0.104 | 0.203 | 0.340 | 1.29 | 1.01 | 0.0040 | 0.45 |  |
| rossler | sde@1.0 | 0.120 | 0.214 | 0.385 | 1.60 | 1.00 | 0.0029 | 1.24 |  |
| rossler | lowpass@24 | 0.131 | 0.255 | 0.491 | 3.24 | 0.94 | 0.0078 | 1.42 |  |
| rossler | tweedie@2.0 | 0.134 | 0.256 | 0.431 | 10.89 | 0.98 | 0.0241 | 0.43 |  |
| rossler | ode@2.0 | 0.104 | 0.200 | 0.344 | 1.28 | 1.01 | 0.0036 | 0.41 |  |
| rossler | gated_res_ode | 0.104 | 0.203 | 0.340 | 1.29 | 1.01 | 0.0040 | 0.45 | 1.00 |
| rossler | paired | 0.257 | 0.359 | 0.561 | 7.80 | 0.88 | 0.0100 | 2.47 |  |
| rossler | gen_ode | 0.263 | 0.355 | 0.510 | 1.62 | 0.93 | 0.0047 | 1.30 |  |
| rossler | proj_nn | 0.131 | 0.290 | 0.526 | 0.00 | 0.90 | 0.0078 | 3.44 |  |
| rossler | oracle_none | 0.133 | 0.101 | 0.089 | 1.63 | 1.02 | 0.0024 | 2.20 |  |
| rossler | real chunks | - | - | - | 1.02 | 1.01 | 0.0016 | 0.18 | |
| vdp | none | 0.033 | 0.064 | 0.167 | 106.81 | 1.03 | 0.0124 | 1.62 |  |
| vdp | tweedie@0.3 | 0.010 | 0.017 | 0.020 | 4.04 | 0.99 | -0.0000 | 0.09 |  |
| vdp | ode@1.0 | 0.008 | 0.010 | 0.015 | 1.57 | 1.00 | -0.0000 | 0.09 |  |
| vdp | sde@0.3 | 0.012 | 0.017 | 0.026 | 7.45 | 1.00 | -0.0000 | 0.56 |  |
| vdp | lowpass@24 | 0.035 | 0.075 | 0.250 | 120.43 | 1.01 | 0.0108 | 1.32 |  |
| vdp | tweedie@2.0 | 0.060 | 0.086 | 0.167 | 125.90 | 0.94 | 0.0148 | 0.17 |  |
| vdp | ode@2.0 | 0.009 | 0.011 | 0.016 | 1.63 | 1.00 | -0.0000 | 0.09 |  |
| vdp | gated_res_ode | 0.008 | 0.010 | 0.015 | 1.57 | 1.00 | -0.0000 | 0.09 | 1.00 |
| vdp | paired | 0.035 | 0.051 | 0.101 | 65.79 | 1.01 | 0.0035 | 1.12 |  |
| vdp | gen_ode | 0.025 | 0.033 | 0.046 | 32.80 | 0.96 | 0.0043 | 0.61 |  |
| vdp | proj_nn | 0.027 | 0.053 | 0.112 | 0.00 | 1.00 | 0.0009 | 2.18 |  |
| vdp | oracle_none | 0.033 | 0.033 | 0.034 | 18.54 | 1.01 | 0.0004 | 1.64 |  |
| vdp | real chunks | - | - | - | 1.02 | 1.00 | -0.0001 | 0.06 | |

## P0/P1. Is there a fidelity problem to fix, and is it feedback or objective?

| system | Panda late NND | oracle late NND | feedback share | Panda late MMD2 | real MMD2 | P0 (NND>1.5 and MMD2>3x real) |
|---|---|---|---|---|---|---|
| lorenz63 | 1.51 | 1.22 | 0.57 | 0.0128 | 0.0058 | False |
| rossler | 3.07 | 1.63 | 0.70 | 0.0067 | 0.0016 | True |
| vdp | 106.81 | 18.54 | 0.83 | 0.0124 | -0.0001 | True |

## P2. Validation-selected ODE corrector: fidelity gain without harm

| system | sigma0 | NND none | NND ode | reduction | p | p(Holm) | MAE c1-2 ratio | late MAE ratio | pass |
|---|---|---|---|---|---|---|---|---|---|
| lorenz63 | 1.0 | 1.51 | 1.10 | 27% | 9.2e-03 | 9.2e-03 | 0.76 | 0.88 | True |
| rossler | 1.0 | 3.07 | 1.29 | 58% | 3.1e-05 | 9.2e-05 | 0.77 | 0.67 | True |
| vdp | 1.0 | 106.81 | 1.57 | 99% | 3.1e-05 | 9.2e-05 | 0.19 | 0.09 | True |

## P3. Synergy: Panda + corrector vs Panda alone vs corrector alone (generator)

| system | MAE c1-2: Panda / +ODE / generator | late NND: Panda / +ODE / generator | synergy (ODE best on both) |
|---|---|---|---|
| lorenz63 | 0.280 / 0.212 / 0.875 | 1.51 / 1.10 / 2.22 | True |
| rossler | 0.199 / 0.154 / 0.309 | 3.07 / 1.29 / 1.62 | True |
| vdp | 0.048 / 0.009 / 0.029 | 106.81 / 1.57 / 32.80 | True |

## P4. Paired-regression corrector (trained on Panda's own rollouts)

| system | late NND: Panda / ODE / paired | reduction ODE | reduction paired | MAE c1-2: Panda / ODE / paired |
|---|---|---|---|---|
| lorenz63 | 1.51 / 1.10 / 2.80 | 27% | -86% | 0.280 / 0.212 / 0.676 |
| rossler | 3.07 / 1.29 / 7.80 | 58% | -154% | 0.199 / 0.154 / 0.308 |
| vdp | 106.81 / 1.57 / 65.79 | 99% | 38% | 0.048 / 0.009 / 0.043 |

## P5. Gate

| system | AUROC Panda-vs-real (all chunks) | AUROC (late) | fraction corrected | gain kept | MAE ratio (gated/none) |
|---|---|---|---|---|---|
| lorenz63 | 1.00 | 1.00 | 1.00 | 100% | 0.865 |
| rossler | 1.00 | 1.00 | 1.00 | 100% | 0.687 |
| vdp | 1.00 | 1.00 | 1.00 | 100% | 0.102 |

## P6. One-shot Tweedie vs sampling at large sigma0

| system | late NND tweedie | late NND ode | ratio | late MMD2 tweedie | late MMD2 ode |
|---|---|---|---|---|---|
| lorenz63 | 2.21 | 1.15 | 1.92 | 0.0074 | 0.0050 |
| rossler | 10.89 | 1.28 | 8.51 | 0.0241 | 0.0036 |
| vdp | 125.90 | 1.63 | 77.05 | 0.0148 | -0.0000 |

## P7. Distortion-perception check (learned model, teacher-forced histories)

| system | r | ratio MSE(ODE sample)/MSE(posterior mean) by chunk 1..6 | Panda teacher-forced MSE / posterior-mean MSE (chunk 1) |
|---|---|---|---|
| lorenz63 | 1.159168 | 1.62 1.84 1.82 1.75 1.67 1.70 | 0.09 |
| rossler | 0.45888 | 1.27 1.56 1.51 1.41 1.73 1.64 | 0.44 |
| vdp | None | 1.78 2.22 3.86 2.59 1.87 3.00 | 3.52 |

## Mechanical verdicts

* **P0**: {'lorenz63': False, 'rossler': True, 'vdp': True}
* **P2**: {'lorenz63': True, 'rossler': True, 'vdp': True}
* **P3**: {'lorenz63': True, 'rossler': True, 'vdp': True}
* **P5**: {'lorenz63': {'auroc': 0.9995081018518518, 'kept': 1.0, 'frac': 1.0, 'mae_ratio': 0.8652749061584473}, 'rossler': {'auroc': 1.0, 'kept': 1.0, 'frac': 1.0, 'mae_ratio': 0.6869789958000183}, 'vdp': {'auroc': 1.0, 'kept': 1.0, 'frac': 1.0, 'mae_ratio': 0.10221420973539352}}
* **P6**: 3/3 systems with NND ratio >= 1.25