# LS8c pre-registration: corrected proximal restoration (PROX), 2026-11-28
Written before any LS8c number was seen. Replaces the invalid LS8a DPOPT arm (loss mismatch, see LS8a findings). No training; deterministic (no RNG), so "one seed" is moot; dev data only; E/W eval sets are not clean held-out (read since LS5); untouched test split NOT used.

## 0. What exactly is being bridged (theory, with status of each statement)
Objects. x = context, y = true future, p(Y|x) the (unknown) conditional law, R(x) = regression corrector tail (trained on a point loss, so approximately a conditional location summary of p(Y|x)). The metrics are functionals of ONE path: MAE vs y; the empirical value distribution of the path (marg, 1-D W1) and its Welch power spectrum (psd). Probes P-INC (increment distribution), P-AC (ACF) are guards.
Two "distributions" in this work are therefore:
 (A) Source: the path-statistics of R's tail, q_R (value distribution shrunk toward the mean) and Psi_R (spectrum with high-frequency deficit). This is the conditional-mean-like, minimum-distortion end.
 (B) Target: the same statistics for the true future, q_Y, Psi_Y. We never observe them; we ESTIMATE them from the context, q_x, Psi_x. This is valid only if the future path is statistically stationary with the context (ergodic invariant measure; plausible for chaotic C, false under level shift/trend in E/W). The oracle diagnostics (LS8a, LS8b Part A; they use y, so leaky) quantify this: gap in Q between context targets and true targets is 0.09 (C), 0.34 (E), 0.65 (W).
We do NOT bridge laws over path space and we do not sample from p(Y|x). A true sample would have the right law but pay an MAE cost (independent draw: E|Y'-Y|^2 = 2 Var, i.e. up to 2x the MSE of the mean; Blau & Michaeli 2018 perception-distortion tradeoff, established; the 2x bound is for MSE distortion at perfect perception, from that line of work, recalled, verify). So any point that matches (B) must lose some MAE vs R: c>0 is expected, the question is how little for a given statistic gain.
Operators as geometry (my derivations, not literature): (i) For the marginal part, if P were a monotone map T of R (rank remap), (1-a)R + aT(R) is exactly McCann displacement interpolation, i.e. the W2 geodesic between the 1-D laws, and the blend is then the optimal-transport path; after the spectrum step P is not monotone in R so this is only approximate. (ii) IAAFT (P) is alternating projection onto the constraint set S(x)={z: marg(z)=q_x, psd(z)=Psi_x}: it returns a point of S, but not the nearest point to R. (iii) PROX is the nearest-point (proximal) problem, min_z ||z-R||_1 + l * D(z,S(x)), whose l->inf limit is the constrained nearest point; it is the perception-distortion optimum for per-path statistic matching with R as the reference. Whether nearest-to-R is nearest-to-y is NOT guaranteed (R is not y); that is the empirical question.
Competing hypotheses for any gain/no-gain: H1 geometry (nearest point in S loses less MAE than IAAFT's point); H2 the loss is already near the frontier set by the target error (context-target bottleneck), so no operator can help; H3 optimisation artefacts (non-convex, init-dependent, spikiness).
Experiment that separates them: PROX from init R vs init P (H3), against the blend frontier (H1), with oracle gap as context (H2; already measured).

## 1. Operator (exact)
Per window, standardise by context mean and max(std,0.1) (A1 floor). Segment seg = [R[336:384] (fixed), z (384 free)] = metric segment steps 336:768 (432).
Lm = mean|sort(seg) - q_x| with q_x = context sorted values linearly interpolated to 432 points (standardised).
Lp = mean over Welch bins 1..64 of |log10((W(seg)+1e-6)/(Psi_x+1e-6))|, Welch exactly as the metric (hann, nperseg 128, overlap 64, constant detrend, density; verified equal to scipy to 2e-16), Psi_x = Welch of the standardised context. No clipping inside the loss (clip would zero gradients).
Li = mean|sort(diff seg) - qd_x| (context increments interpolated to 431 points). Used only in family PROXRI; in that family P-INC is partly OPTIMISED, so it is no longer an independent guard there (P-AC and the others remain).
Loss = mean|z - R_tail| + l (Lm + Lp + mu Li). Adam, 1000 steps, lr 0.05 cosine to 0.1x, deterministic, all arms identical settings; windows of a type batched together.
Families (each with the same 8-point grid l in {0.03,0.06,0.1,0.2,0.3,1,3,10}, mu as stated): PROXR (init R, mu=0) PRIMARY; PROXP (init P=project2 of R, mu=0); PROXRI (init R, mu=1).
Reference arms: BASE (R tail), BLEND8 alpha grid {0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0} (alpha=1 is P/PROJ; computed with the verified project3). Matched: 8 grid points each, same selection rule, same pools, same metrics, same step budget not applicable to blend (closed form).

## 2. Validity gates (checked BEFORE any comparison reading)
V-SANITY: PROX with l=0 reproduces BASE (max abs diff < 1e-9).
V-CONV (stop subset, first 200 windows per type, PROXR l=1): 3000 steps vs 1000 steps: relative loss change <= 2%, |dQ| <= 0.02, |dc| <= 0.01; also lr 0.02 vs 0.05 at 1000 steps: |dQ| <= 0.02. Else PROX-INVALID.
V-FEAS (eval, PROXR l=10): marg and psd ratios (to BASE) each <= 1.3 x those of BLEND8 alpha=1 on every type. Else PROX-INVALID (implementation again, not frontier evidence; no further proximal attempt without the user).
If any gate fails the other readings are reported as invalid.

## 3. Selection and readings
Selection on stop pools (600 evenly spaced windows per type; E/W/C pools), eval sets for test (T1=C 504 windows, ETT x4 = E 56 each, weather=W 168). Rule (LS7a): within a family, among grid points with stop c <= cap and P-INC, P-AC ratios <= 1.10, pick minimum stop Q (Q = sqrt(psd_ratio * marg_ratio), ratios to BASE as geometric mean over series); ties within 0.005 -> smaller l / alpha. Caps C {0.05,0.10,0.15}, E 0.01, W 0.01; main reading uses C 0.10.
Test metrics reported: c = mae720 ratio - 1, Q, psd, marg, P-INC, P-AC, spread.
PROX-BEATS: for PROXR, test point lies below the BLEND8 test frontier by >= 0.03 Q (every blend point with c <= c_prox has Q >= Q_prox + 0.03) on >= 2 of 3 types at main caps. PROX-EQUAL: |Q_prox - Q_blend| <= 0.03 on all types at selected points. PROX-WORSE: Q_prox - Q_blend > 0.03 on >= 2 types.
INIT-EFFECT: |Q(PROXR) - Q(PROXP)| >= 0.03 on any type -> optimisation/non-convexity matters (H3).
TEMPORAL guard: PROXR P-AC and P-INC ratio vs blend <= 1.10.
Descriptive only (not tests): PROXRI vs PROXR; per-series win fraction vs blend with 95% bootstrap CI over series; MAE-cost per unit Q gain.
Interpretation rules written in advance: PROX-BEATS would be a real bridge improvement but with the E/W-reuse caveat and needs untouched-test confirmation; PROX-EQUAL means the blend is at the frontier for this statistic set (consistent with H2 but not proof); PROX-WORSE with valid gates would be evidence against H1.
Confound controls: same R, same context targets, same metric segment, same stop/eval windows, same selection rule and grid size, deterministic optimiser identical across arms; only the operator differs.
