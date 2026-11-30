# LS3 pre-registration (2026-11-27, written before any LS3 number): learned D on top of projection, D6 continuation, cross-fit plan
Context: LS2 (claude/LS2-findings-2026-11-27.md) gave LS-NULL: at 0.69M params / 4000 steps no learned D matched fixed projection (P1_ctx) on single-trajectory distribution; D6 was still improving at the cap. One seed, dev data, CPU. E/W eval windows are not clean held-out (A2).

## Questions
Q-c: once B's tail has been projected onto the context statistics, does a learned stage add anything (MAE and/or distribution) or does it harm? Not a size contest between projection and networks; a complementarity test.
Q-b: is D6's LS2 result an under-training artefact? (cheap version only: continue D6 for 4000 more steps; no larger model in this round.)
Q-a: is the in-sample B optimism (B-shift 0.89 on ETT) inflating any D result? (cross-fit B; design below, run later.)

## Design
(c) Arms D1p / D5p / D6p = LS2 arms D1 / D5 / D6 (same nets, losses, schedule, cap 4000, eval every 250, patience 8, seed 0) but input tail = projection of B's tail (IAAFT-style, context full, 40 iterations, same routine as P1_ctx) for train, stop and eval windows; the residual is added to the projected tail. Normalisers recomputed at the projected tail. Training pools = same 8000+2000 windows per type; B still in-sample (caveat).
(b-lite) D6x: warm start from LS2 D6 checkpoint, fresh AdamW, warmup 200, peak lr 2.5e-4 cosine to 1e-5 over 4000 steps, same data and loss as D6 (original B input). Not equivalent to an 8000-step cosine run; it is a continuation.
Readout/analysis: as LS2 (ls2_analyze.py unchanged: ratios to B, bootstrap CIs, vs P1_ctx). Reference rows B, P1_ctx, P1_c256 and all LS2 rows are carried over unchanged.

## Pre-registered readings
Per arm and type, vs_proj as in ls2_analyze (WORSE if psd or marg > 1.10x P1_ctx, or |log spread| > 1.10x projection's, or any median MAE horizon > 1.02x P1_ctx; BETTER if psd or marg <= 0.90x P1_ctx or any median MAE horizon <= 0.97x, and not WORSE; else TIE).
- LS3-ADD: an arm is BETTER on >= 2 types. Learned stage adds beyond projection.
- LS3-HARM: an arm is WORSE on >= 2 types. 
- LS3-NEUTRAL: otherwise (mostly TIE).
- LS3-MAEGAIN: some arm's median mae720 <= 0.97x P1_ctx on both E and W while not WORSE on distribution.
- LS3-COPY (D1p control): D1p spread < 0.5 on >= 2 types means pointwise L1 collapses the distribution even from a projected start (D1 did in LS2: 0.28/0.52/0.66); reported, not a pass/fail.
- LS3-BREAK: D5p or D6p single-draw psd or marg > 1.5x P1_ctx on >= 2 types: the learned stage destroys the imposed statistics.
- LS3-UNDERTRAINED (D6x vs LS2 D6): stop loss improves >= 5% AND chaotic marg ratio <= 0.70 (D6: 0.80). LS3-NOT-UNDERTRAINED: stop loss improves < 2% OR chaotic marg improves < 5% relative. Else LS3-PARTIAL-UNDERTRAINED. D6x reaching LS-DIST (C marg <= 0.40) is reported separately.
Priors (stated now): LS3-ADD 25%, NEUTRAL 35%, HARM 40%; MAEGAIN 40%; BREAK 20% (D5p), 15% (D6p); UNDERTRAINED 35%, PARTIAL 35%, NOT 30%; D6x reaches LS-DIST on C 5%.
Alternatives to keep in mind when reading: (i) ADD could come from B's in-sample optimism (a gain relative to B on training-like windows) rather than a general effect; (ii) NEUTRAL/HARM could reflect that the residual net has little to learn at this scale rather than that no structure remains; (iii) MAE gains of D1p/D5p could be from median-of-16 smoothing, which projection alone does not get (compare against P1_ctx median, as the rule does).

## Decisions
LS3-ADD with no BREAK: test on a cross-fitted B (Q-a) and then 3 seeds for the finalist before any claim. NEUTRAL/HARM: report that at this scale a learned stage adds nothing on top of projection; next is (a) then the scale question. UNDERTRAINED: a larger-model run (d=256, 8000 steps, D6/D5 only) gets its own pre-registration. NOT-UNDERTRAINED: do not scale D6 on this CPU.

## Q-a cross-fit design (provisional; amended before running)
2 folds over training windows (by series, not by window overlap); train B_fold on fold A, roll fold B's windows, swap; stop and eval pools unchanged. Re-run the best LS3 arm and D1 on cross-fitted pools. Implementation requires reading the B training code in lane.py/lane_chaos.py (on the laptop); a separate amendment states the exact procedure and the time of the first fold before the second starts. Reading: an LS3 gain "survives" if its ratio to P1_ctx on the cross-fitted pool keeps its sign and >= half its size.
