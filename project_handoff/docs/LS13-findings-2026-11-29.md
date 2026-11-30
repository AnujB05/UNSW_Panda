# LS13 findings: projection+mix vs eval-time stand-ins for published correctors (2026-11-29)
Pre-reg: claude/LS13-preregistration-2026-11-29.md. Code ls13_run.py / ls13_analyze.py (checkpointed). SCOPE: stand-ins only (ELF-STYLE = blend with context-fitted ridge chain; ANALOGUE-STYLE = blend with seasonal-mean chain). NOT reproductions of ECHO/ELF/delta-Adapter/UEC-STD; the learned-error correctors (UEC-STD, delta-Adapter) were not implemented.
## Results (20 cells per stand-in, 5 datasets)
- D1 realism (ours lower matched-cost Q by >=0.05): ELF-STYLE 20/20 (Q 0.56 vs 0.98), ANALOGUE-STYLE 17/20 (0.55 vs 0.97). TRUE for both. The stand-ins never win on Q (0/20).
- D2 their axis (best MAE): stand-in better than ours by >=0.01 in 55% (ELF-STYLE; mean best c -0.045 vs ours -0.009) and 90% (ANALOGUE-STYLE; -0.114 vs -0.022). TRUE for both: blending with a better linear/seasonal forecast is the better accuracy corrector, by a lot on traffic/electricity/solar bases that are poor on MAE.
- D3 composition (stand-in at 0.4, then our projection a=0.4): Q<=0.8 with c within +0.02 of the stand-in alone in 80% (ELF) / 70% (ANA) of cells (>=70% required: TRUE both). Mean Q 0.98->0.57 (ELF), 0.74->0.47 (ANA); mean c -0.0095->-0.0219 and -0.0675->-0.0664, i.e. composition keeps the accuracy gain while adding realism.
- D4 downstream at w=0.4, stand-in/ours median: peak 1.46/1.32, exceedance 1.05/1.03, ramp 1.56/1.20, top-decile F1 1.27/1.22 (ratios to base; >1 = stand-in's ratio is higher; direction of "better" differs by metric, so read with the LS10 convention before quoting).
## Decision rule outcome
D1 true and D2 true: positioning = COMPLEMENTARY. They fix accuracy (when the blend partner is better than the base); we fix realism; the two compose. This does NOT support "better than all existing correctors on almost all metrics".
## Caveats and alternative readings
- D1 is partly structural: blending toward a smoother forecast lowers spread, so a stand-in's Q sits near 1 by construction, and its matched-cost point is its largest-weight point (c very negative, not +0.02). The comparison shows realism is not obtained by accuracy blending; it does not show our operator is better than a competitor designed for realism (C1-C4 in LS10 were those).
- D2: the stand-ins win partly because the partner (ridge, seasonal mean) beats Panda/Chronos/trained net on MAE at 384-768 steps on these data (LS9c/LS10 observation); a learned corrector could be stronger or weaker. Not tested.
- Confidence: high for D1/D2/D3 as measured on these stand-ins; low for any statement about the published methods themselves.
## Remaining gap
UEC-STD / delta-Adapter-style learned correctors need base rollouts on training windows and retraining per base; ECHO/ELF actual code not used.
