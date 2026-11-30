# LS8c findings: corrected proximal restoration (PROX), 2026-11-28
Pre-reg: LS8c-preregistration-2026-11-28 (no amendments). Deterministic, dev data, E/W eval sets reused (not clean held-out), untouched test split NOT used. Raw: /home/claude/ls8c/out/ls8c_rows.csv, ls8c_out.txt.

## Validity gates (pre-registered; failure => other readings invalid)
- V-SANITY pass (l=0 reproduces BASE, 1e-16).
- V-FEAS pass on C/E/W (PROXR l=10 psd/marg within 1.3x of PROJ; it is much better on psd on C and W).
- V-CONV: C FAILS (loss changes 3.8% from 1000 to 3000 steps, dQ(lr 0.02) = +0.046, limits 2% and 0.02). E and W pass (loss change 0.8%/1.3%, |dQ| <= 0.002).
=> Formal reading: PROX-INVALID as registered. The C numbers depend on the number of optimiser steps and lr, i.e. the C "frontier" is not a fixed property of the operator. Corrected psd/marg match is not yet converged on C.

## Observations (E/W gates pass; C shown for completeness, not interpretable)
Test ratios to BASE, selected on stop (E/W cap 0.01): E blend a=0.4 c -0.010 Q 0.621; PROXR l=0.3 c +0.008 Q 0.496. W blend a=0.5 c -0.007 Q 0.814; PROXR l=0.06 c +0.005 Q 0.735. These selected points are at different c, so dQ(selected) is NOT a matched comparison.
Frontier (pre-registered PROX-BEATS test, 0.03 Q below blend at c <= c_prox): C true (invalid gate), E false (E l=3: Q 0.44 at c +0.011 vs blend 0.46 at c +0.017, equal within noise), W true (Q 0.735 at c +0.005 vs best blend with c <= 0.005 Q 0.81). Formal PROX-BEATS reading on 2/3 types, but see gates and guard.
TEMPORAL guard FAILS on every type vs the blend (PROXR/BLEND8 P-AC, P-INC: C 2.81/1.53, E 1.19/1.17, W 1.15/1.19; limit 1.10). On C the blend repairs ACF error to 0.27 of BASE, PROX only to 0.76. PROX is better on psd/marg (the Q metric) and worse on increments/ACF than the blend.
INIT-EFFECT: PROXR vs PROXP Q diff C -0.209 (large, consistent with non-convergence), E/W ~0. MAE: PROX always costs c +0.005..+0.07; the blend reaches negative c at moderate alpha on E/W.
Per-series bootstrap (PROXR better in log-Q on 100%/89%/67% of series C/E/W) compares unmatched c points; discount it.

## Interpretation (not established)
- PROX is a better way to buy psd at small MAE cost on W (and psd on E), but this is confounded: PROX optimises exactly the Welch functional of the metric on the metric segment against a Welch-smoothed context target, whereas IAAFT imposes a raw, noisy single-realisation periodogram on the 384-step tail. Alternatives: (H1) nearest-point geometry loses less MAE; (H4) metric/target alignment (smoother, segment-matched target) explains the psd gain; (H5) soft penalty trades temporal structure (ACF, increments) for spectral level; (H3) optimisation state. No ablation separates H1/H4/H5. Confidence that H1 specifically is the cause: Low. Confidence that PROX beats the blend on W psd/marg at small c: Medium (E/W gates pass, one deterministic run, W reused eval set), but it does not pass the temporal guard.
- Theory used (see pre-reg): perception-distortion tradeoff (established), blend as W2 geodesic for the marginal if P were monotone in R (my derivation, approximate here), PROX as nearest-point in the constraint set (definition). Context-estimated targets are valid only under stationarity; oracle gap 0.09 C / 0.34 E / 0.65 W (leaky) remains the ceiling issue, so none of these operators can fix E/W level shift.
## Next (not started)
1. Fix C convergence (more steps / L-BFGS / continuation in l) and rerun V-CONV.
2. Separate H4: IAAFT-style projection with Welch-aligned target, and PROX with a raw-periodogram target.
3. Add ACF/increment-aware term or evaluate with guards in the objective; then untouched-test confirmation.
