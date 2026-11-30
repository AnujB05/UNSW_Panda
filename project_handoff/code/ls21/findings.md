# LS21 findings: one jointly fitted design (2026-11-29)
Pre-reg: claude/LS21-preregistration-2026-11-29.md. Code ls21_run.py, ls21_control.py, ls21_analyze.py. 12 cells (electricity, traffic, solar x panda, seasonal, ridge, net); fitted on the same first-70% windows as STACK/UEC.
## JOINT (pre-registered)
Chosen by the constrained rule: lambda 0.02 (electricity, dose a 0.20), 0.02 (traffic, a 0.15), 0.05 (solar, a 0.18); val/train MAE ratio 0.96, 0.88, 0.69 (no overfit sign; solar validation is easier than training).
Mean over 12 cells: JOINT c -0.220, Q 0.548 (Q<=0.80 in 92%); STACK (L2/NNLS) c -0.114, Q 0.925; STACK+OURS c -0.112, Q 0.513.
- J1 (better than two-stage STACK+OURS: c lower by >=0.01 with Q within +0.05): TRUE (c 0.108 lower, Q +0.035).
- J2 (Q<=0.80 in >=85%): TRUE (92%).
- J3 (within +0.02 of STACK in >=75%): TRUE (100%: JOINT is below STACK's MAE in every cell).
- J4 (seasonal-base cells c <= +0.05): TRUE (-0.002 electricity, -0.049 traffic, -0.005 solar; STACK+OURS was +0.096, +0.012, +0.275).
## Post-hoc control (amendment A1, written after seeing the JOINT result; not pre-registered)
J1 compared against an L2-fitted stack. JOINT fits an MAE (L1) objective, so the gain could be the loss rather than the joint design. Control: the same per-chunk convex weights fitted by MAE alone (lambda = 0; L1STACK), then the fixed projection a = 0.4 (L1STACK+OURS).
- L1STACK: c -0.224, Q 0.68 (Q<=0.80 in 75%).
- L1STACK+OURS: c -0.193, Q 0.444 (Q<=0.80 in 92%); seasonal-base cells +0.037, +0.020, -0.014.
- JOINT vs L1STACK+OURS: JOINT has 2.7 points lower MAE change (-0.220 vs -0.193) and 0.10 higher Q (0.548 vs 0.444).
## Reading (reviewer view)
Observation: almost all of JOINT's advantage over the pre-registered two-stage comparator comes from fitting the stack with an MAE loss instead of least squares (L1STACK alone already gets c -0.224; and fixes the failure region: with L1 weights the seasonal-base cells need only +2-4 points after projection). The joint fit then buys a lower dose (a about 0.18) and slightly more MAE at the price of realism: a different point on the same frontier as L1STACK+OURS (c -0.193/Q 0.44 vs c -0.220/Q 0.55). So H-flat is the better reading for the joint fit; the L1 loss is the real finding.
Alternatives: (1) the L2 stack in LS19 was a weak comparator (NNLS minimises squared error; the metric is MAE; heavy-tailed solar errors); (2) the joint fit adds nothing beyond choosing a dose per dataset; (3) JOINT's per-dataset dose could be chosen on val; with a fixed a=0.4 the two-stage design has Q 0.44, better realism.
Caveats: LS19 conclusions about STACK vs UEC were made with an L2 stack and a UEC trained with SmoothL1 on residuals; an L1 stack makes the accuracy side stronger still (c -0.224 vs UEC -0.053). The output is base-independent per dataset (library design); it is a combination of forecasters, not a correction of one base. Panda gets near-zero weight on most chunks. One seed; three datasets; ETT/weather/Chronos not covered; train/val period shift on solar.
Confidence: high that MAE-fitted stacking is far better than the NNLS stack and fixes the seasonal-base cost in these 12 cells; medium that JOINT adds nothing over L1STACK+OURS beyond a frontier shift; low on generalisation outside electricity/traffic/solar.
## Decision
Single design to carry forward: per-chunk convex stacking of the available forecasters fitted with an MAE loss (base always in the library), then the projection at a = 0.4 (or the jointly fitted dose if more accuracy is wanted at the price of realism). Next: replace UEC-STD's L2-type comparators in the report, rerun the equal-data comparison with L1 stacking against UEC on ETT/weather when raw files are staged, and add a second seed.
