# Lane: RP (Panda-in-the-loop) vs RO (Panda-free) + equal-window control — 2026-11-25
Status: seed 0, ETT only (5 eval sets: ETTh1/h2/m1/m2 + weather), dev data. Series-bootstrap 95% CI of mean log-ratio of long-horizon MAE (<1 = first arm better).

## Observations (ETT series)
| arm | vs Panda h336 / h720 | vs seasonal_mean h336 / h720 | spread | psd |
|---|---|---|---|---|
| RO_S_E (12000 windows) | 0.876 [0.84,0.91] / 0.873 [0.83,0.91] | 0.950 [0.92,0.98] / 0.958 [0.94,0.98] | 0.41 | 2.15 |
| RP_S_E (4000 windows, Panda chain) | 0.996 [0.95,1.05] / 0.990 [0.94,1.05] | 1.080 [1.04,1.13] / 1.086 [1.05,1.13] | 0.65 | 1.41 |
| RO4_S_E (RO on the same 4000 windows) | 0.897 [0.86,0.93] / 0.888 [0.85,0.93] | 0.972 [0.94,1.01] / 0.974 [0.95,1.00] | 0.42 | 1.85 |
- R9: RP/RO = 1.137 [1.10,1.18] (h336), 1.134 [1.10,1.17] (h720).
- Equal-window control: RO4/RO = 1.024 [1.013,1.035] (h336), 1.017 [1.004,1.031] (h720); RO4/RP = 0.900 [0.87,0.93], 0.896 [0.87,0.92].
- R11 (ETT specialist on weather): RP_S_E and RO_S_E both tie Panda (no transfer). RO_S_W beats Panda on weather (0.862/0.872) but not clearly the seasonal mean (0.954 / 1.009).
- RO4 held-out chained L1 best at step 500 (then rose: 0.962 -> 0.986 -> 1.019), i.e. it overfits 4000 windows quickly; RP best at step 2000.

## Reading (pre-stated rule: RO4/RO <= ~1.05 => window count not the cause)
- Window count explains ~2% of the ~13% RP-vs-RO gap. Medium-high confidence the RP deficit is NOT just fewer training windows.
- Remaining candidate explanations (none isolated): (1) Panda-driven drift is a poor training signal vs the net's own drift (train/eval mismatch; DAgger round untested); (2) the CPF/anchor-on-F form is worse than the ridge-anchored RO form; (3) Panda's forecast as input adds noise/overfitting at this data size. Low confidence on which.
- Implication: on ETT the gain comes from a small rollout-aware forecaster, not from correcting Panda. Not established for chaotic data.
- Caveats: one seed; ETT margin over seasonal mean ~3-5% (CI touches 1 for RO4); RO4 early-stopped at 500.

## Ops note
run_ro4.bat unset LANE_SHAPES/LANE_NP_ARMS (empty `set X=` deletes the variable), so the control process also started RPG/NP arms; stopped after RO4 finished. Rows from lane_ro4 other than RO4_S_E should be ignored.
