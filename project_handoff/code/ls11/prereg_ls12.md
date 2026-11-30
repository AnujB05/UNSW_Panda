# LS12 pre-registration: adaptive mixing strength (2026-11-29; written before any LS12 number)
## Question
The fixed strength a = 0.4 costs too much MAE on two kinds of base (LS10: seasonal mean on electricity/traffic/solar, +2.4% to +5.9%; Chronos on traffic and solar, +3.5%/+3.8%) and, by construction, applies the same dose to a base that is already realistic. Can a context-only gate that sets the dose from how collapsed the base's tail is remove those costs while keeping the realism gain?
Hypotheses: H-gate (the spread deficit of the base tail predicts how much reshaping a window needs; a dose proportional to it cuts cost where the base is already realistic, with little loss of Q elsewhere); H-flat (any gate is just a smaller average a; no better than lowering the fixed a, i.e. the matched-cost frontier of SEQ); H-wrong-feature (the cost is not about spread but about phase accuracy of the base, so a spread-based gate cannot fix it).
## Gate (frozen now; uses only the context and the base's forecast, never the truth)
r = std(R_tail) / std(context) per window (R_tail = base steps 385-768; context std = the window's own 512 values). delta = max(0, 1 - r). Window dose a_i = a_max * min(1, delta / delta0), with a_max = 0.6 and delta0 = 0.5 (G1, primary). Output: (1 - a_i) R + a_i P, P = projection(R) as in LS10.
Disclosure: a_max = 0.6 and delta0 = 0.5 were chosen after seeing the LS10 summary (mean frontier over the 25 eval cells), so the primary rule is not clean-held-out. Mitigation: (i) sensitivity grid a_max in {0.4, 0.6, 0.8} x delta0 in {0.3, 0.5, 0.7} is reported in full; (ii) exchange rate (not used in any K reading and not in the LS10 summary used to set the rule) is reported separately as a small holdout; (iii) the comparison arm below gets the same look.
## Arms
G1 (primary); SEQ(a=0.4) and SEQ(a=0.2) (fixed, existing); the SEQ frontier a in {0.1,...,1.0} for matched-cost comparison; ORACLE = per-cell best fixed a under c <= +0.02 (descriptive ceiling, uses eval data).
Cells: same 25 real-data cells as LS10/LS11 (5 groups x B1-B5). Chaotic (B1 Panda, B4 net): descriptive only (c reported against the LS9a frontier: SEQ a=0.5 c +0.047, a=0.7 +0.088).
## Readings
A1 COST: G1 has c <= +0.02 in >= 23 of 25 cells and no cell above +0.05. Prior 50%.
A2 REALISM KEPT: mean Q over cells <= SEQ(a=0.4) mean Q + 0.04 (LS10: 0.54) and Q <= 0.80 in >= 90% of cells. Prior 70%.
A3 BEATS FIXED a: G1 mean c is lower than SEQ(a=0.4) mean c by >= 0.005 AND A2's Q condition holds. Prior 45%.
A4 BEATS MATCHED-COST FIXED a (the test of H-flat): in >= 60% of cells, G1's Q is lower than the SEQ-frontier Q interpolated at G1's own cell cost c by >= 0.02. Prior 35%.
A5 DOWNSTREAM (descriptive): ds_peak, ds_exc, ds_ramp, ds_f1 ratios for G1 vs SEQ(a=0.4), medians over cells.
## Decision rules
A1 and A2 and A4 true: gating is a real improvement; adopt G1 as the default operator. A1 and A2 true, A4 false: the gate works only as a smaller average dose (H-flat); report the SEQ frontier as the honest trade-off and drop the gate. A1 false: H-wrong-feature (or the cap is too tight for these bases); name the cells that still fail. A2 false: the gate removes realism with the cost.
## Caveats stated now
Windows reused; one Panda; Chronos on an 8-series subset; the gate's two constants are not clean (see disclosure); features are windowwise so a per-window dose varies inside a series.
