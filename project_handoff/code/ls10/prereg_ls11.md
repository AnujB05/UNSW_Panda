# LS11 pre-registration: parallel bridge vs sequential reshape-and-mix (2026-11-29; written before any LS11 number)
## Question
Is bridging the regressor R with an INDEPENDENT context-statistics path S (parallel) better than reshaping R itself (sequential: P = projection(R), then mix)? Also: does an independent S, which can be drawn repeatedly, give a useful set of trajectories around R?
Competing hypotheses: H-seq (P shares R's phases, so the mix loses less MAE; sequential wins at matched cost); H-par (S carries the right distribution without inheriting R's smoothness; with a horizon-dependent weight, parallel wins); H-same (both reach the same frontier). Evidence so far (LS2): independent draws from a corrector cost 16-28% more MAE than their median (theory: an independent draw doubles MSE), and the hard hand-off to a context surrogate (LS7/P1) cost 30% MAE on chaotic at h720. This argues for H-seq at matched cost; no test of a mixed parallel bridge exists.
## Arms (all on the SAME stored base chains as LS10: bases B1 Panda, B2 seasonal, B3 ridge, B4 rollout net s0; groups chaotic(B1,B4 only), ETT, weather, electricity, traffic, solar; exchange descriptive; B5 Chronos added if its chains are complete)
SEQ: (1-a)R + aP, P = projection(R) (existing, a-grid {0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0}).
PAR1: S = project3(white-noise init, context target quantiles, context amplitude) (random phases, independent of R; fixed seed per window); (1-a)R + aS, same a-grid.
PAR2 (horizon-ramped): weight w_h = a * (h/384) over tail steps h = 1..384 (0 at the hand-off, a at the end); same a-grid, applied to S.
SEQR (control): ramped weight as PAR2 but applied to P.
ENS (secondary): K = 8 independent S draws; members (1-a)R + aS_k at a = 0.4; report single-member metrics, median-of-members MAE, and ensemble CRPS (energy form: mean|member - y| - 0.5 mean|member_j - member_k|, per step, averaged) vs the deterministic base (CRPS = MAE).
## Readings (cells = base x group, real data, as LS10)
P1 PARALLEL BEATS SEQUENTIAL: at matched cost c = +0.02 (Q interpolated along the a-grid as in LS10), PAR1 or PAR2 has Q lower than SEQ by >= 0.03 in >= 60% of cells. Prior 25%.
P2 RAMP HELPS: SEQR lower Q than SEQ by >= 0.03 at matched cost in >= 60% of cells. Prior 40%.
P3 ENSEMBLE USEFUL: ENS CRPS < base MAE (deterministic CRPS) by >= 3% in >= 60% of cells, and median-of-members MAE <= base MAE x 1.02. Prior 45%.
P4 DOWNSTREAM (descriptive): DS peak/exceedance/ramp ratios for PAR1, PAR2, SEQ at a = 0.4.
## Decision rules
P1 true: parallel is the better bridge; the paper's operator changes. P1 false, P2 true: keep sequential, add the horizon ramp. P1 and P2 false: keep SEQ as is; parallel adds nothing for point trajectories. P3 true (independent of P1): report the ensemble extension as a separate claim (uncertainty from independent surrogates around R); P3 false: no support for the ensemble claim.
## Caveats stated now
Random phases mean S is independent of the context's phase structure (no seasonality unless R supplies it); weights are not tuned per base; K = 8 draws and one seed; CRPS here is an energy-score estimate on single series windows; eval windows reused; ETT/weather conclusions are exploratory.
