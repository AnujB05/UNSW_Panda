# LS14 pre-registration: combined corrector COMBO = partner blend, then projection (2026-11-29; before any LS14 number)
## Motivation (observation, LS13)
Partner blends (ridge / seasonal) fix MAE and leave realism near 1; projection+mix fixes realism at ~zero MAE cost; stacking them at one setting (w=0.4, a=0.4) kept both gains in 70-80% of cells. Question: can ONE fixed, base-agnostic recipe be chosen on development cells and then hold on held-out cells?
## Operator
Z = partner forecast from the context only (ridge chain B3 = context-fitted linear forecaster; seasonal chain B2 = seasonal mean; MIX2 = (ridge+seasonal)/2). T = (1-w)R + w Z on the tail (steps 385-768; head untouched). Output = (1-a) T + a * projection(T) (projection as in LS10, '000a'). Needs only the base forecast and the context.
## Selection (clean split, frozen now)
Dev cells = ETT and weather (10 cells: 5 bases x 2 groups). Test cells = electricity, traffic, solar (15 cells). Grid: partner in {ridge, seasonal, MIX2}, w in {0.2,0.4,0.6,0.8}, a in {0.2,0.3,0.4,0.5}. Rule: among grid points with mean dev c <= 0 and max dev c <= +0.03, take the lowest mean dev Q; if none qualify, take the lowest mean dev c. The selected (partner,w,a) is then evaluated ONCE on the test cells; no re-selection. Cells with partner identical to the base (ridge base with ridge partner, seasonal base with seasonal partner) are kept (w then has no effect) to keep the base set uniform.
Chaotic systems: no ridge/seasonal partner is meaningful (period-free); COMBO is not evaluated there (reduces to projection+mix, LS9a). Stated limit.
## Readings (test cells, 15)
E1 COST: c <= +0.02 in >= 13/15 cells (87%) and mean c <= -0.01. Prior 60%.
E2 REALISM: Q <= 0.80 in >= 85% of cells and mean Q <= 0.60. Prior 65%.
E3 BEATS COMPONENTS: vs OURS alone (SEQ a=0.4): mean c lower by >= 0.01 and mean Q higher by <= 0.05; vs the same partner blend alone at the selected w: mean Q lower by >= 0.2 and mean c within +0.01. Prior 55%.
E4 BASE-AGNOSTIC SAFETY: worst-cell c over the 15 test cells <= +0.05. Prior 55%.
E5 downstream (descriptive): ds_* ratios vs base, medians.
## Decision rules
E1,E2,E3 true: adopt COMBO as the headline corrector (with the recipe fixed). E1 false: the partner blend injects cost where partner is worse than the base; report which cells and say a partner-quality gate is needed. E2 false: blending removed realism; lower w or raise a (new study). E3 false: COMBO is not better than its parts; keep them separate.
## Caveats
Dev/test split is by dataset, one seed, Chronos on 8-series subset; partner chains are the same ridge/seasonal used as bases, so on cells where the partner equals the base the blend is inert; selected constants are only validated on three datasets; exchange and chaotic not covered.
