# LS19 + LS20 findings (2026-11-29)
Pre-reg: claude/LS19-LS20-preregistration-2026-11-29.md. Code ls19_run.py / ls19_analyze.py. Same 12 cells as LS18 (electricity, traffic, solar x panda, seasonal, ridge, net); stack and UEC trained on the same first-70% windows.
## Mean over 12 cells (c = mean MAE change vs the cell's base, Q = realism, lower is better)
UEC c -0.053, Q 0.79 | OURS(a=.4) c -0.005, Q 0.53 | UEC+OURS c -0.042, Q 0.50 | STACK c -0.114, Q 0.93 | STACK+OURS c -0.112, Q 0.51 | PROJ->UEC c -0.017, Q 0.52.
## LS19 readings
- V1 (UEC's edge is data, not mechanism): TRUE. A learned convex stacking (per-chunk NNLS weights over the four forecasters, same training windows) has mean c 0.061 lower than UEC.
- V2 (STACK+OURS composes): FALSE. Q <= 0.80 in 92% (passes) but cost stays within +0.02 of STACK in only 33% of cells: the projection costs 2-6 points on top of an already accurate stack (e.g. traffic/ridge -0.080 -> -0.035; electricity/panda -0.362 -> -0.338).
- V3 (best stack): TRUE. STACK+OURS beats UEC+OURS by 0.070 in mean c with mean Q +0.013 (0.513 vs 0.500).
## LS20 readings
- W1 (PROJ->UEC beats UEC+OURS on c by >=0.01): FALSE (PROJ->UEC c -0.017 vs -0.042; it is 2.5 points worse).
- W2 (seasonal-base cells <= +0.02): FALSE (+0.057 electricity, +0.046 traffic, +0.032 solar).
- W3 (learned stage undoing the projection): FALSE (Q 0.520 vs OURS 0.530). The learned stage after the projection neither restores the deficit nor recovers the cost.
## Reading and caveats (reviewer view)
Observation: with matched training data a simple stacking beats UEC-STD on MAE by a wide margin and composes with our projection at near-equal Q; order accuracy-then-realism is better than realism-then-learned.
Important caveat: STACK is not a corrector of the base; for Panda cells it gives Panda weight ~0 on most chunks (weights in run log), so the Panda cells compare "use a better forecaster" with "correct Panda". A fair reading: given same data, the accuracy side is best served by combining the four forecasters, not by learning a residual on one base. It also fails where the base is already best: solar/seasonal STACK c +0.377 (val MAE of stack 0.321 vs seasonal 0.231), so a selector that can fall back to the base is still needed there (same failure region as LS12-LS17).
Alternatives: (1) stack weights are pooled per chunk and per dataset and fit on the first 70% of the series, which differs from the last-20% test regime in solar; (2) UEC with a wider hidden size or tuned coefficient grid might close part of the gap; (3) the stack gain on Panda is dominated by Panda's long-horizon weakness, so on stronger bases the gap shrinks.
Confidence: high that STACK beats UEC on MAE here and that the order swap does not help; medium that the composition cost on top of an accurate stack is real (33% within cap); low about generalising to ETT/weather/Chronos (not run).
## Pipeline decision
Accuracy stage: learned stacking over available forecasters (or UEC where only one base is available); realism stage: projection at a fixed dose; order accuracy-then-realism. Open: a base-fallback selector for cases where the stack is worse than the base.
