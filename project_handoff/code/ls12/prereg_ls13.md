# LS13 pre-registration: our operator vs published-corrector-style competitors (2026-11-29; before any LS13 number)
## Question
On the same bases and the same metrics, is the projection+mix operator better than the correction mechanisms used by published correctors, on the realism axis (our claim) and, separately, on the MAE axis (theirs)?
## HONEST SCOPE (read first)
These are NOT reproductions of ECHO, ELF, delta-Adapter or UEC-STD. No paper's code or trained components are used. They are eval-time, context-only stand-ins for the mechanism families, built from stored chains:
- ELF-STYLE: blend the base tail with an online linear forecaster fitted on the context (stand-in: the stored ridge chain B3, i.e. the context-fitted linear forecaster already used as a base). Output (1-w)R + w*Ridge, w on the a-grid.
- ANALOGUE-STYLE (ECHO family, retrieval of historical analogues): blend the base tail with a seasonal/analogue forecast from the context (stand-in: the stored seasonal-mean chain B2). Output (1-w)R + w*Seas.
- UEC-STD and delta-Adapter (learned error / residual correctors trained on validation errors of the base): NOT implemented here; they need the base rolled out on held-out training windows. Stated as a gap, not a loss or a win.
Consequence: any "we beat published correctors" statement from this study is limited to "we beat these two eval-time blending stand-ins", and must be worded that way.
## Arms
OURS = SEQ projection mix (existing LS11 rows, a grid). ELF-STYLE, ANALOGUE-STYLE as above, same grid w in {0.1,...,1.0}. Cells: the same 25 real-data cells; a stand-in is skipped on the cell where it equals the base (ELF-STYLE on B3_ridge; ANALOGUE-STYLE on B2_seasonal), so 20 cells each. Metrics as before (c = mae720 ratio-1, Q = sqrt(psd*marg ratio), spread, ds_*).
## Readings
D1 REALISM (our claim): matched-cost Q at c=+0.02 (interpolated on the grid with a (0,1) anchor, as LS10): OURS lower than the stand-in by >= 0.05 in >= 80% of that stand-in's cells, for each stand-in. Prior 80%.
D2 THEIR AXIS (MAE): best (minimum) c over the grid per cell. Report mean, and the fraction of cells where the stand-in's best c is below OURS' best c by >= 0.01. If >= 50%, we say plainly the stand-in is the better accuracy corrector. Prior that stand-ins win D2 on >= 50% of cells: 55% (blending with a better forecast should help MAE).
D3 DOES NOT CONFLICT (composition, descriptive): apply OURS on top of the stand-in blend at w=0.4 (stand-in first, then projection a=0.4 on the blended tail). Report c, Q vs the stand-in alone. If composition gives Q <= 0.8 with c within +0.02 of the stand-in alone in >= 70% cells, we say the operators are complementary.
D4 DOWNSTREAM (descriptive): ds_peak/exc/ramp/f1 ratios at matched cost, medians.
## Decision rules
D1 true and D2 true: positioning = complementary (they fix accuracy, we fix realism; compose). D1 true and D2 false: ours is better on both axes versus these stand-ins. D1 false: the realism claim over eval-time blending is not supported; say so. Never generalise to the four published methods.
## Caveats
Stand-in blends use bases already evaluated; Chronos on an 8-series subset; windows reused; matched-cost interpolation approximates; one seed.
