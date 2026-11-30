# LS9b pre-registration: reshape-and-mix applied to the plain rollout net on ETT and weather (2026-11-29; written before any LS9b number)
## Why
The report's ETT/weather claim chains two results: (E1) the plain rollout net beats Panda; (E2/E3) reshaping + linear mix gives realism at ~no accuracy cost. E2/E3 were measured on the Panda-anchored net RP_S, whose MAE is about Panda's on ETT (0.998 vs Panda), not on the plain rollout net RO_S (0.89 vs Panda). The combination was never measured.
## Question
Applied to R = RO_S chains, do the reshaped/mixed forecasts keep (a) most of the realism gain at near-zero MAE cost and (b) the MAE advantage over Panda and the seasonal mean?
Competing hypotheses: H-ok (reshaping is net-agnostic; realism gain similar, MAE advantage kept); H-cost (RO is more accurate and more smoothly wrong, so the projection P costs more MAE per unit Q); H-anchor (RP_S was the right base for realism because Panda's forecast carries spectral content that RO lacks).
## Design (everything frozen now)
- R: RO_S_E seed 0 on ETT (ETTh1/h2/m1/m2 eval sets, 56 windows each), RO_S_W seed 0 on weather (168 windows); chained 6 chunks of 128 (no Panda input); stop pools = the LS pool_{E,W}_stop (600 evenly spaced windows each, as LS7-LS8); eval sets = the same l1/eval_*.npz windows (E/W eval sets are reused, not clean held-out).
- P: context projection '000a' on the tail 385-768 of R, blend (1-a)R + aP, grid a in {0.05,0.1,...,0.5,0.6,...,1.0} (15 points, as LS7a BLEND).
- Selection (LS7a rule, per type, stop pool only): among a with stop c <= 0.01 (c = mae720 ratio to BASE=R minus 1) and P-INC, P-AC ratios <= 1.10, minimise Q = sqrt(psd*marg ratios); ties within 0.005 -> smaller a. Report selected a on the eval sets.
- References on the same windows: Panda chain (stored, laptop), seasonal mean (3 periods; period 24/96/144 given), and the existing RP_S pipeline results (LS7a: E blend a=0.4 c -0.010 Q 0.621; W a=0.6 c -0.003 Q 0.810).
- One seed (RO seed 0); series-level geometric means; bootstrap over series for CIs.
## Readings (test = eval sets)
- V1 COST: selected a has test c <= 0.02 on E and on W, and temporal ratios <= 1.10. Prior 60%.
- V2 REALISM: selected test Q <= 0.65 on E and <= 0.80 on W (the LS7a thresholds). Prior E 55%, W 40%.
- V3 END-TO-END ACCURACY: selected pipeline MAE720 ratio to Panda has a 95% bootstrap CI (over series) entirely below 1 on E and on W; and ratio to the seasonal mean <= 1.00 on E. Prior 70% (E vs Panda), 60% (W vs Panda), 50% (E vs seasonal).
- V4 VERSUS RP_S: selected RO pipeline Q within +-0.05 of the RP_S pipeline Q on each type (descriptive: supports H-ok); report the MAE difference to Panda of both pipelines.
## Interpretation rules (written now)
V1-V3 true on both types: the report's combined claim on ETT/weather is supported (dev data, one seed, reused eval sets). V1 or V2 false on a type with V3 true: the realism gain does not transfer to the more accurate base; state the trade-off size. V3 false: the mix erases the regression advantage. V4 gap > 0.05 with RO worse -> H-anchor (Panda forecast carries useful spectral content) stays alive; not tested here.
## Caveats stated now
E/W eval sets reused (LS2-LS8); stop pools overlap RO's early-stopping segment (selection mildly optimistic); one seed; seasonal baseline given the period; Panda forecasts are the stored laptop chains; no untouched ETT/weather segment exists (stage 2 uses new datasets).
