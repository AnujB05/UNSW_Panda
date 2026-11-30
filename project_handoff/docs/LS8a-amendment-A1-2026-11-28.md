# LS8a amendment A1: confound controls and exact definitions (written BEFORE any LS8a number)
Date 2026-11-28. Requested by the user: settings and hyperparameters must not confound the comparison across operator families.

## Exact definitions (fix what the pre-reg left open)
- Tail n = 384 (steps 385-768). Per window, m, s = mean, std of the full 512 context; Z', R', targets are (value - m)/s inside the optimiser, mapped back after.
- Marginal target tq: sorted context values interpolated to n points (identical to project2). Spectral target: amp = KK.amp_base(context, n) (identical to project2), summarised as band-mean of log(amp + 1e-6) over KK.E_T bands (48 geometric bands, bins 1..192).
- Lm = mean |sort(Z') - tq'| (W1 between equal-size empirical measures). Ls = mean over the 48 bands |bandmean(log(|rfft(Z')|+1e-6)) - target|. Loss = mean|Z' - R'| + l (Lm + Ls). l in {0, 0.03, 0.1, 0.3, 1, 3}; l = 0 must return R exactly (sanity).
- Optimiser (fixed a priori, never tuned on eval): Adam, init Z = R, lr 0.02 cosine-decayed to 0.002, 300 steps, full batch per window set (windows independent).
- Oracle targets: tq from the sorted true tail, amp = |rfft(true tail)|; P_oracle = project2(R tail, true tail, None, 40). Oracle arms are never eligible in any selection and never counted as a corrector.
- Window variants: context statistics from the last 256 or last 128 steps (amp_base on that slice, tq from that slice's sorted values); standardisation stays on the full context.

## Confound controls
1. Selection freedom is not in DPOPT's favour: DPOPT chooses among 5 l values; the blend comparator uses the full 16-point alpha grid (LS7a). Any bias is conservative against DPOPT.
2. Same data, stop-pool selection, caps (C 0.05/0.10/0.15; E, W 0.01), eligibility guards (P-INC, P-AC <= 1.10) and 3% noise convention as LS7a. Oracle and target-variant arms use the identical optimiser settings.
3. Targets are literally the context statistics P uses, so DPOPT-vs-blend differs only in the operator.
4. Optimiser-setting sensitivity is measured on the stop pools only (CONV phase): l in {0.3, 1} x steps {100, 300, 1000} at lr 0.02, and lr {0.005, 0.05} at 300 steps. Rule: if c or Q changes by > 0.02 between 300 and 1000 steps, DPOPT-300 readings are labelled UNDER-CONVERGED and a 1000-step rerun is done as a separate, dated amendment (not silently replacing). If lr sensitivity exceeds 0.03 Q, readings are labelled SETTING-SENSITIVE.
5. NOT-FEASIBLE rule from the pre-reg stays: l = 3 must reach marg ratio <= 1.3 x PROJ's marg ratio on eval; else DPOPT readings are void.
6. Extras (acf L1 lags 1-48, increment W1 on first differences, rolling-variance log-ratio L1, window 48) are report-only; they cannot rescue a failed gate.
7. Sanity: DPOPT l=0 equals BLEND_0.0 exactly; DPOPT l=3 should lower Lm and Ls vs R (diagnostic columns saved).

## Protocol for exhausting the remaining options one by one
Each further family (copula/ensemble reconstruction, nudging, wavelet joint statistics, Schrodinger/flow bridge) gets its own dated pre-reg using this same protocol: <= 6 hyperparameter configurations, fixed before running; selection only on stop pools; same caps and guards; the plain blend as constant comparator; one analyzer; oracle diagnostics labelled; sensitivity checks on stop pools only. Order proposed: LS8a (proximal) -> depending on TARGET-GAP either LS8b (better targets) or LS8c (ensemble/copula) -> nudging -> wavelet -> learned bridge last.
