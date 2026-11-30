# LS22 pre-registration (written before any LS22 number was seen), 2026-11-29

## Question
Does the single combined design COMB = [MAE-fitted (L1) per-chunk convex stack of {panda, ridge, seasonal, net} (base always in library)] -> [projection, a=0.4, tail steps 385-768]
(a) recover MAE versus its base and versus the published-code corrector UEC-STD, and (b) keep the realism gain (Q), across six datasets and two seeds?

## Data / splits
- Datasets: ETTh1, ETTh2, weather (raw CSVs from the user's ts_data), electricity, traffic, solar (as LS18-LS21).
- ETT/weather EVAL windows = the stored eval windows used throughout development (NOT clean; disclosed). ETTm1/ETTm2 unavailable -> not run.
- ETT/weather fit windows come from the 60-70% slice of the series (stack weights, UEC training); coef/selection windows from the 70-80% slice; eval windows are the test (80-100%) windows. Reason: nets were trained on the 0-60% slice, so in-sample net chains would bias the stack. elec/traffic/solar: 0-70% fit, 70-80% select (as LS18).
- Seeds: seed 0 and 1 change the fit-window sampling rng and UEC init/split; eval windows, nets, Panda fixed. (Not independent replicates of net training.)

## Arms (per dataset x base in {panda, seasonal, ridge, net}, per seed)
BASE; UEC (UEC-STD linear ECM, coef chosen on select windows); STACK_L2 (NNLS); COMB (L1 stack + proj a=0.4); COMB_NB (COMB with ridge/seasonal/net removed from library => stack only of base = pure projection, ie OURS a=0.4).
Metrics as before: c = mae720 ratio-1 vs the cell BASE (geo-mean over series), Q = sqrt(psd ratio * marg ratio).

## Pre-registered readings (cell = dataset x base x seed; 'win' counts)
H1 (accuracy): COMB c < 0 in >=75% of cells, and median c(COMB) <= median c(UEC) - 0.03.
H2 (realism): COMB Q <= 0.80 in >=75% of cells; median Q(COMB) <= 0.65.
H3 (vs UEC realism): Q(COMB) < Q(UEC) in >=75% of cells.
H4 (no harm): c(COMB) <= +0.02 in >=80% of cells.
H5 (accuracy cost of the dose): median c(COMB) - c(L1 stack alone is not run; use COMB vs STACK_L2 gap) reported descriptively only.
Dataset-level view: report per dataset medians; a dataset where COMB c>0 on the panda base is reported as a failure. Differences <3% = noise. No threshold changes after seeing results. Any deviation will be listed.
