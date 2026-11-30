# LS7a pre-registration (2026-11-28, written before any LS7a number): best bridge per type (chaotic C, ETT E, weather W) with selection and test separated
Context (LS2-LS6, one seed, dev data, Panda/B base): regression tail R (= B's tail) and the projected tail P (P1_ctx) have complementary strengths; "bridge" here means any parametric path from R towards P (blend, horizon ramp, band-wise mixing, quantile mapping, residual-only projection). LS6 showed that a residual-only projection fixes the MAE cost of projection on TREND while the blend does not, and left open whether any operator beats a finely graded blend (A2) and how sensitive the trend filter is (A3); learned stages (LS2-LS5) lost to cheap operators at CPU scale, so a Schrodinger-bridge / flow-matching bridge is NOT in this stage (it is a later arm if cheap operators leave a gap). Questions: (Q1) for each type, which bridge gives the best distribution at a stated MAE cost, when the choice is made on data not used for testing? (Q2) do the types need different bridges, or does one bridge serve all three? Scientific interest: a per-type recipe is only useful if its selection transfers to held-out data and if the types really differ.
Disclosure: the operator family below was assembled after seeing the LS5/LS6 results on the eval sets, so the family is informed by those outcomes (adaptive). Selection within the family uses only the stop pools; the eval sets are used once for the test readout. No LS6 operator has been evaluated on the stop pools yet.

## Categories (stage 1)
Labels by source, never by forecaster error: C = chaotic (42 dev systems), E = ETT (ETTh1, ETTh2, ETTm1, ETTm2, pooled), W = weather. These are labels to find the best bridge per label; whether features explain differences is a later question (LS7b). Base model: Panda + B only (Chronos later).

## Data and splits (no training in this stage)
- Selection data: the stop pools (2000 windows per type; B did not train on them; B used them only for its own early stopping): C = validation series, E/W = a later validation segment, with the cached projected tails (pool_{t}_stop_proj.npz). Pre-run check (reported before any result): for C, the stop-pool series must be disjoint from the eval dev systems; for E/W the stop segment must precede the eval segment. If a check fails, that type is reported as exploratory.
- Test data: the existing eval sets (C dev systems; E, W final segments). E and W eval windows are NOT clean held-out (LS2 A2): E/W conclusions are exploratory.
- Windows within a pool overlap and come from few series: bootstrap uncertainty on the stop pool is by window and is optimistic; on the eval sets it is by series.

## Bridge family (fixed now, 62 arms)
1. BLEND a in {0, 0.05, 0.1, ..., 0.5, 0.6, 0.7, 0.8, 0.9, 1.0}: (1-a)*R + a*P (15 arms).
2. HRAMP a_max in {0.25, 0.5, 0.75, 1.0}: linear ramp from 0 at step 385 to a_max at step 768 (4).
3. RESIDW trend window w in {48, 96, 192} x a in {0.25, 0.5, 0.75, 1.0}: project the detrended tail, keep R's moving-average trend, blend with R at a (12).
4. BAND weights (w_low, w_mid, w_high) in {0, 0.5, 1}^3 on the FFT bands of Delta = P - R (low: period > 192 incl. DC, mid 48-192, high < 48) (27).
5. QM a in {0.25, 0.5, 0.75, 1.0}: rank-preserving quantile mapping of R toward the context quantile function (4).
Controls: BASE (R) and PROJ (P, a = 1).

## Selection rule (per type tau; applied only to the stop pool)
Metrics as in LS5/LS6 (ratios to BASE by geometric mean; c = mae720 ratio - 1; Q = sqrt(psd*marg); P-INC, P-AC probes). An arm is eligible if (i) c <= cap and (ii) P-INC and P-AC ratios to BASE are <= 1.10 (temporal guard). Caps: C: 0.05, 0.10, 0.15 (three selections); E and W: 0.01 (one selection). Selected arm = eligible arm with the smallest Q; ties (within 0.005 in Q) -> the arm with fewer free parameters, then smaller a. Also selected under the same rule: the best plain BLEND arm (BL*), and one pooled arm per cap (CWE*) chosen to minimise the mean Q over C, E, W subject to every type's cap and the temporal guard.

## Pre-registered readings (all on the test sets, selection fixed first)
- B7-TRANSFER: the selected arm's test c <= cap + 0.01 and its test temporal ratios <= 1.10, for each type and cap. Prior: C 70%, E 60%, W 60%.
- B7-C-GAIN: at cap 0.10, the selected arm on C has test Q <= 0.50 (full projection is 0.34 at c 0.13; blend 0.5 is 0.62 at c 0.03). Prior 65%.
- B7-EW-GAIN: at cap 0.01, selected test Q <= 0.65 on E and <= 0.80 on W (blend a=0.25 gave 0.74 and 0.87). Prior 45% (E), 40% (W).
- B7-BEATS-BLEND: the selected arm's test Q is lower than the best plain blend's test Q (BL*) by >= 0.03 at test c within the same cap + 0.01, per type and cap. Prior: C 25%, E 20%, W 20% (most structured operators did not clearly beat a fine blend in LS6).
- B7-TYPE-DIFF: the type-specific selected arms differ between C and E/W in operator family or in strength a by >= 0.25. Prior 70%.
- B7-ONE-BRIDGE: the pooled arm CWE* is within 0.03 in test Q of each type-specific arm on all three types (the types do not need separate bridges). Prior 40% (conflicts with TYPE-DIFF).
- B7-SHRINK: stop-pool Q of the selected arm minus its test Q is <= 0.05 in absolute value (selection does not overfit). Prior 60%.
Alternatives to keep in mind: (i) a selected arm may be best on the stop pool because of segment shift between stop and eval (E/W), not because the bridge is better; (ii) 62 arms with a rule that picks the minimum make selection noisy; shrinkage is checked by B7-SHRINK; (iii) Q (psd and marg) is our own composite; (iv) caps are my choice and change the result; (v) the chaotic stop pool may be easier or harder than the dev systems.
Decision rules: TRANSFER true and BEATS-BLEND false for a type -> adopt the selected blend (or the selected arm if it is simpler) as that type's documented bridge. BEATS-BLEND true for a type -> replicate on a second seed / another set of series before using it. ONE-BRIDGE true -> stop making per-type recipes; keep one bridge and move to the router question only if TREND-like cases remain. TYPE-DIFF true and ONE-BRIDGE false -> recipe table per type is justified; build the feature study (LS7b) on more series. All gains small (< 0.03 over blend): a learned/stochastic bridge (Schrodinger bridge or flow matching) is a separate, later pre-registration with explicit priors.
Caveats: one seed; selection windows overlap and come from few series; E/W test windows not clean held-out; Q composite; B-in-sample effects are small (LS3 A1) but series-level leakage between B, the pools and the eval sets is not excluded; no Chronos yet.
Files to be written before the run: dn_ls7a.py, ls7a_analyze.py (null control: all arms equal to BASE -> nothing eligible except BASE; positive control: planted better arm selected and confirmed on test). Not run.
