# LS19 + LS20 pre-registration (2026-11-29; before any LS19/LS20 number)
## Why these two, and what is deliberately not run
After LS18 (UEC-STD beats us on MAE; we beat it on realism; composition costs MAE on some bases) the two candidate improvements with the best information per cost:
LS19 (fair data): UEC trains on same-series earlier windows; our accuracy stage did not. Give the accuracy stage the same training windows (a learned stacking over the four forecasters) and compare. This tests the leading alternative explanation of UEC's edge (data, not mechanism).
LS20 (operator-aware order): learn the MAE corrector AFTER the projection, on projected tails, so the learned stage can remove the projection's MAE cost while the projection fixes realism.
Not run now (stated): constrained/proximal projection (LS8c-e showed the PROX arm moves along the same accuracy-realism frontier, no free gain; prior of a gain here <15%); in-loop projection (needs per-chunk projection semantics, not defined); retraining Panda-conditional correctors beyond UEC.
## Shared data and cells
Same as LS18: electricity, traffic, solar; train windows = first 70% of series, val = 70-80%, eval = stored eval windows; bases panda, seasonal, ridge, net (12 cells). Exchange excluded (windows too short). ETT/weather/Chronos not covered.
## LS19: STACK
Library: the four 768-step chains (panda, ridge, seasonal, net), computed on train windows (cached chains where available) and val windows. For each chunk j in 0..5 of the horizon and each dataset: non-negative least squares weights on pooled train windows (y_chunk vs sum_k w_k F_k chunk), then normalised to sum 1 (convex combination). Eval STACK = weighted combination of the stored eval member chains. Arms: STACK; STACK+OURS (projection a=0.4 on the tail of STACK); compared with UEC and UEC+OURS from LS18 and with the base. Each cell's c, Q are relative to that cell's base.
V1 (data not mechanism): STACK mean c <= UEC mean c + 0.01 over the 12 cells. Prior 60%.
V2 (composes): STACK+OURS has Q <= 0.80 in >= 85% of cells and c within +0.02 of STACK in >= 75% of cells. Prior 55%.
V3 (best stack): STACK+OURS mean c lower than UEC+OURS mean c by >= 0.01 with mean Q within +0.05 of UEC+OURS mean Q. Prior 45%.
## LS20: PROJ then UEC (operator-aware)
For each base: T = base tail projected and mixed at a=0.4 (as before; steps 385-768, chunks 3-5). A learned corrector (same authors' ErrorCorrector, same recipe as LS18, input = [last 128 steps of the current trajectory, projected chunk], target = truth - projected chunk, chunks 3-5 only, trained on train windows whose tails were projected with the same operator on their own contexts) is applied post-hoc to the three tail chunks with a coefficient chosen on val (grid as LS18). Head (steps 1-384) is the uncorrected base. Compare with UEC+OURS (LS18) and OURS.
W1: PROJ->UEC mean c lower than UEC+OURS mean c by >= 0.01 AND Q <= 0.80 in >= 80% of cells. Prior 40%.
W2: on the three seasonal-base cells, PROJ->UEC c <= +0.02 in each. Prior 30%.
W3 (diagnostic): mean Q of PROJ->UEC vs OURS alone: if PROJ->UEC mean Q exceeds OURS mean Q by >= 0.10 the learned stage is undoing the projection (alternative: it removes the realism it was supposed to keep).
## Decision rules
V1 true: UEC's MAE advantage is attributable to data access; the fair statement is "equal accuracy given equal data". V1 false: the learned residual mechanism itself helps beyond blending. V3 true: replace UEC with STACK in the pipeline. W1 true and W3 false: adopt operator-aware order. W1 false: keep accuracy-then-realism order.
## Caveats
Stacking and UEC share the 70% training windows; weights are per dataset (one pooled weight per chunk); one seed; coefficient grid edge as LS18; 12 cells; windows reused.
