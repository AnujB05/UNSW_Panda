# LS23 pre-registration (written before any LS23 number was seen), 2026-11-29

## Questions
Q1 (alternative explanation): is COMB's gain just "a better forecaster in the stack"? Controls (base-independent, same windows/fit as LS22): 
 - BEST1_OURS = the single member (panda/ridge/seasonal/net) with the lowest MAE on the selection windows, then projection a=0.4;
 - NOPANDA_OURS = L1 stack over {ridge, seasonal, net} only, then projection a=0.4.
Q2 (seed axis): net training seeds 1 and 2 (existing checkpoints) replace net seed 0 (in the stack library, the B4 base, and eval chains); everything else as LS22.

## Cells
Datasets/seeds: ETTh1, ETTh2, weather (fit-window seeds 0,1), electricity, traffic, solar (fit-window seed 1 only; seed-0 windows for these were not rebuilt) = 9 dataset-seeds x 4 bases = 36 cells for Q1. Q2: same 36 cells x net seeds {1,2}. Same caveats as LS22 (ETT/weather eval windows are dev-reused; ETTm unavailable).

## Readings (fixed now)
C1: COMB is NOT reducible to the best single member if median c(COMB) <= median c(BEST1_OURS) - 0.02 AND median Q(COMB) <= median Q(BEST1_OURS) + 0.05. If not met, the claim is downgraded to "pick a good member, then project".
C2: Panda's role: if median c(NOPANDA_OURS) is within 0.02 of median c(COMB), the gain is not attributable to Panda in the library (reported, not a pass/fail).
C3: for each net seed in {1,2}: COMB c<0 in >=75% of cells, Q<=0.80 in >=75% of cells, and median c within 0.03 of the LS22 (net seed 0) median on the same cells.
Differences <3% = noise. No threshold changes after seeing results; deviations listed.
