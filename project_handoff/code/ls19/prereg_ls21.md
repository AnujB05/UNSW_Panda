# LS21 pre-registration: one jointly fitted design (accuracy and realism together) (2026-11-29; before any LS21 number)
## Why
The pipeline so far fits two pieces separately: an MAE stage (stacking or UEC) and a projection at a fixed dose. LS19 showed the cost of the projection on top of an accurate stack (within 2 points of STACK in 33% of cells) and the failure region (accurate-but-flat bases). A single design fits the mixing weights and the realism dose together under one constrained objective, so the trade-off is made inside the fit (with the base available as a member) rather than imposed afterwards. Hypotheses: H-joint (joint fitting lowers cost at equal realism); H-flat (it only finds a point on the same frontier as STACK+projection); H-overfit (extra freedom overfits the 70% training windows).
## Design (JOINT), per dataset, fitted on the same first-70% training windows as STACK/UEC
Members: the four chained forecasts (panda, ridge, seasonal mean, net). Output tail Y = (1-a) T_w + a P0 for steps 385-768; head = T_w. T_w = per-chunk convex combination (softmax logits, 6 chunks x 4 members). P0 = projection (as before, a fixed operator) of the tail of the NNLS stack T0 (LS19), computed on each window's own context; a = sigmoid(logit), one scalar per dataset. Loss over training windows: MAE(Y, truth over 768 steps) + lambda * (PSD distance + marginal distance on steps 337-768, truth-based; PSD = mean |log10 ratio| of a Welch-style power spectrum (segments 128, hop 64, Hann); marginal = mean |sorted(Y) - sorted(truth)|). Adam, 300 full-batch steps, lr 0.05, initial weights = NNLS weights, initial a = 0.3. lambda in {0, 0.02, 0.05, 0.1, 0.2, 0.5}.
## Selection of lambda (constrained rule, frozen now; validation windows only)
Choose the largest lambda whose validation MAE is <= 1.02 x the validation MAE of the lambda = 0 model. Evaluate that model once on the held-out eval windows. Output is the same for all four bases of a dataset (the base is one of the members); c and Q are computed against each base separately (12 cells as LS18/LS19).
## Readings (12 cells)
J1 (BETTER THAN TWO-STAGE): JOINT mean c lower than STACK+OURS (LS19) mean c by >= 0.01 with mean Q <= STACK+OURS mean Q + 0.05. Prior 35%.
J2 (REALISM): Q <= 0.80 in >= 85% of cells. Prior 65%.
J3 (CONSTRAINT HOLDS): JOINT c within +0.02 of STACK (accuracy-only) in >= 75% of cells. Prior 50%.
J4 (FAILURE REGION): c <= +0.05 on each of the three seasonal-mean-base cells (STACK+OURS: +0.096, +0.012, +0.275). Prior 30%.
J5 (diagnostic): chosen lambda and dose a per dataset; train-vs-val gap in the objective (overfit check: val MAE/train MAE).
## Decision rules
J1 and J2 true: adopt JOINT as the single design. J1 false, J2 true: H-flat; keep the two-stage pipeline (simpler). J2 false: realism lost in the fit. J4 informative either way.
## Caveats
One P0 per window (fixed, not differentiated through); only a scalar dose; base-independent output per dataset (so ``base-agnostic'' here means library-based, not corrector of one base); one seed; 12 cells; 3 datasets; UEC not part of the library.
