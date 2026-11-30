# LS16 findings: base-quality router for projection dose (2026-11-29)
Pre-reg: claude/LS16-preregistration-2026-11-29.md. Code ls16_run.py / ls16_analyze.py. Dev = ETT+weather (8 cells), test = electricity, traffic, solar (12 cells); bases panda, seasonal, ridge, net; Chronos excluded.
## Selected on dev
a_max 0.4, tau 0.05 (4 grid points qualified; dev mean c -0.0235, max +0.022, Q 0.547). The four a_max=0.4 settings are indistinguishable (Q 0.547-0.559).
## Test (12 cells)
ROUTER: c <= +0.02 in 9/12, worst +0.066 (solar seasonal), mean c -0.0788, mean Q 0.497, Q<=0.80 in 92%. Fixed a=0.4 on the same selector tail: mean c -0.0782, mean Q 0.498. SEL only (no projection): c -0.0822, Q 0.815.
- G1 COST: FALSE (9/12 < 11; worst +0.066).
- G2 REALISM: TRUE.
- G3 FEATURE INFORMATIVE: FALSE, and the sign is opposite to H-quality. Spearman(e, per-window log MAE ratio of projection vs tail) = +0.252 on test windows (needed <= -0.2); +0.037 on dev windows.
- G4 BEATS FIXED a: FALSE (mean c differs by 0.0006).
- G5 BEATS MATCHED-COST FIXED a: FALSE (0/12).
## Why the router did nothing (observation)
The feature e (best-member backtest MAE over context std) has median 0.39 (IQR 0.29-0.57, min 0.06) and every window exceeds the smallest tau (0.05), so with a_max 0.4 the selected router assigns full dose a=0.4 to every window: it is the fixed a=0.4 arm (test rows identical to 2-3 decimals). Median e by base is 0.389-0.396 across all four bases (it is the min over the same library, so it does not depend on the base), and by dataset 0.25 (solar) to 0.59 (ETT). It is a series-difficulty feature, not a base-quality feature.
Honest note: this is partly my pre-registered tau grid being too low for the feature's actual scale, which I did not check before registering. I am not re-running with larger tau, because the one feature-level diagnostic (G3) does not support the hypothesis anyway (wrong sign, small).
## Reading
H-quality: not supported (G3). H-wrong-feature: favoured for this feature (low-to-medium confidence; one feature, one scale). H-flat: not testable here because the router saturated. The seasonal-base cells (+2.2% to +6.6%) remain the failure region.
Alternatives: (1) the cost cell is determined by the base identity (a seasonal-mean base has no noise to keep), which no context-only feature that is blind to the base can see; the router would need the base's own backtest error relative to the library's best (a base-specific feature, e.g. m_base / min_k m_k), not min_k m_k alone; (2) projection cost depends on phase accuracy of the tail (needs a different diagnostic); (3) the cost is irreducible for strongly periodic series (the realism target is wrong there).
Untested next feature: rho_base = m_base/min_k m_k (backtest ratio of the base to the best member). Would need a new pre-registration; its dose mapping must be chosen on the feature's measured range on dev only.
Confidence: high that the specified router is inert; high that e is not base-sensitive; low on why the seasonal-base cells cost.
