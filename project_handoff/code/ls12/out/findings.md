# LS12 findings: adaptive mixing strength (2026-11-29)
Pre-registration: claude/LS12-preregistration-2026-11-29.md (frozen before any number). Code: ls12_run.py / ls12_analyze.py; rows ls12_rows.csv; checkpointed.
Implementation detail not in the pre-reg: context std floored at 1e-8 (constant-context weather windows otherwise gave NaN; dose becomes 0 there).
## Primary G1 (a_max 0.6, d0 0.5), 25 real-data cells
- A1 COST: FALSE. c <= +0.02 in 14/25 cells; worst +0.072 (solar/Chronos); mean c +0.0103 (SEQ 0.4: +0.0021).
- A2 REALISM KEPT: FALSE. mean Q 0.530 (SEQ 0.4: 0.542, so the mean condition holds) but Q <= 0.80 in only 22/25 = 0.88 (< 0.90). Fails by one cell.
- A3 BEATS FIXED a: FALSE (G1 mean c is higher than SEQ 0.4, not lower).
- A4 BEATS MATCHED-COST FIXED a: FALSE. G1 Q is >= 0.02 below the SEQ frontier at its own cost in 5/25 cells (0.20; needed 0.60).
- A5 (descriptive, median ratio G1/SEQ 0.4): ds_peak 0.90, ds_exc 0.97, ds_ramp 0.87, ds_f1 1.00 (larger doses move peaks/ramps more, at higher MAE; same as frontier movement).
## Sensitivity grid (9 settings)
No setting satisfies A1 and A2 and A4. Settings with a_max 0.4 satisfy A1 (23-24/25 cells) but give up Q (mean 0.58-0.64 vs 0.54) and beat the frontier in at most 0.40 of cells. Settings with a_max 0.6/0.8 keep or improve Q but break the cost cap (6-18/25 cells within cap).
## Where it fails (observation)
The gate gives large doses to bases whose tail is collapsed (Panda, ridge, trained net on ETT, electricity, traffic), which is where MAE cost sits (e.g. ETT/Panda +0.043 vs +0.020 at fixed 0.4), and small doses to the seasonal-mean cells, which cost the most under fixed a but whose tail has normal spread (electricity/seasonal Q 0.80 vs 0.57 at fixed 0.4; cost drops +0.059 to +0.025). So it removes the cost where I targeted it only by also giving up the realism there.
## Chaotic (descriptive)
G1 c +0.067 / Q 0.51 (Panda), +0.065 / 0.55 (net) vs SEQ 0.4 c +0.033 / Q 0.62 and +0.030 / 0.67: the same movement along the frontier.
## Exchange holdout
Not scored: exchange rows lack the SEQ frontier arm (LS11 did not run exchange). Not a reading.
## Verdict
Decision rule: A1 false -> H-wrong-feature (primary), with H-flat consistent (the sensitivity grid sits on or inside the SEQ frontier: 0.40 of cells at best beating it by 0.02). Spread deficit of the base tail is not a useful dose signal on this evidence. Confidence: high that G1 as specified fails its pre-registered readings; medium that the gate is useless in general (only one feature and one functional form tested; constants were chosen post-hoc, which would favour the gate, so the failure is not explained by the disclosure). Alternatives not excluded: cost depends on phase error of the base (needs truth-free proxy, e.g. disagreement between ridge and base), or per-series dose from context seasonality strength.
Recommendation: keep fixed a (0.2-0.4) and report the frontier as the honest trade-off; drop the gate.
