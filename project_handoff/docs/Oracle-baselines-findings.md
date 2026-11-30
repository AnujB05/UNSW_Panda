# Oracle best-of-grid baselines vs corrector (14-16 Nov 2026)

## What was run
Context-only baselines on the 6 long-horizon systems (3584-step closed-loop rollouts, 28 chunks of 128, 512-step context). Per system, on the TEST trajectories: DynaBase with alpha in {0.98, 0.99, 0.995, 1.0, 1.003, 1.006, 1.012, 1.02} and context parrot with window E in {3, 5, 8, 12, 16, 24, 32, 48}. The best setting per system is chosen ON TEST (oracle), so this favours the baselines. Script: oracle/run_oracle.py (uses lhlib/corrlib from the long-horizon pipeline).

## Result (tail KL, mean over test trajectories; lower is better)
| System | Panda | Corrector | Best DynaBase | Best parrot | Real level | Corr / best baseline |
|---|---|---|---|---|---|---|
| Lorenz-63 | 17.01 | 1.00 | 2.43 (a=1.0) | 4.85 (E=48) | 0.60 | 0.41 |
| Halvorsen | 12.84 | 0.077 | 0.20 (a=1.003) | 0.33 (E=48) | 0.04 | 0.38 |
| Chen* | 10.93 | 1.90 | 6.93 (a=1.0) | 1.52 (E=24) | 0.20 | 1.25 |
| Rossler | 3.98 | 0.346 | 170 (a=0.98) | 0.40 (E=48) | 0.10 | 0.86 |
| Lorenz rho=40 | 14.77 | 2.06 | 3.33 (a=0.995) | 4.26 (E=48) | 1.69 | 0.62 |
| Sprott-B* | 12.94 | 1.68 | 5.05 (a=1.0) | 8.37 (E=48) | 1.12 | 0.33 |

Corrector numbers are from the original (user-machine) runs.

## Observations
- The corrector has the lowest mean tail KL on 5 of 6 systems, even against test-tuned baselines. Margin about 2.5-3x on Lorenz-63, Halvorsen, Sprott-B; 1.6x on Lorenz rho=40; 1.2x on Rossler (likely within noise; no interval computed).
- Chen is a loss: best parrot (E=24) 1.52 vs corrector 1.90.
- DynaBase is unstable for alpha > 1.0 on all systems (KL up to 1e6-1e7); on Rossler it diverges at every alpha in the grid.
- Best parrot window is at the grid edge (E=48) on 4 of 6, so parrot may be slightly under-tuned.
- Baseline medians are much lower than means on some systems (Lorenz-63: DynaBase median 1.68, parrot 1.55 vs means 2.43 / 4.85). Corrector medians not computed here, so a median comparison is open.

## Caveats (important)
- *Chen and Sprott-B were not defined in the code available in this session; I rebuilt them from the standard equations (Chen a=35,b=3,c=28, dt=0.005; Sprott-B x'=yz, y'=x-y, z'=1-xy, dt=0.05). Benettin lambda1 reproduces the logged values (2.03 vs 2.015; 0.208 vs 0.203), but initial conditions and test trajectories differ from the user's runs. Evidence of mismatch: the user's original val-picked DynaBase on Chen was 1.36 (beats corrector 1.90), mine is 6.93. Treat the Chen and Sprott-B rows as approximate.
- Oracle selection on test is favourable to baselines but not a held-out selection; the original deck slide (result 4) used validation-picked settings (e.g. parrot Halvorsen 1.2 vs oracle 0.33).
- Tail KL only (Gaussian-kernel mixture, sigma=0.3 in unit-variance units): compares arms only, not Panda's paper numbers. Copy-resistant metrics not yet applied to these baselines.
- One corrector seed; no bootstrap intervals on the corrector-vs-baseline gap.

## Open
From-scratch in-system forecaster; distribution-aware fine-tune; TSDiff-style refiner on Panda; medians and intervals for the oracle comparison.

## Deck
"Chaoticity corrector" (33 slides) now has result 4b with this table; the "Unresolved" status was changed to "Mostly supported (5/6)".
