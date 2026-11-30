# M1: matched-training "learned hand-off" denoiser, EDM vs flow-matching bridge (pre-registration, written BEFORE any M1 number)
Date: 2026-11-27. Dev data only (T1 chaotic, 42 series / 504 windows, test split untouched). ONE seed (seed 0) by user decision; all results single-seed.

## Question
Hand-off (B for 384 steps, then IAAFT surrogate of the context) is the only arm that has moved the distribution on chaotic series (marg 0.23x B, psd 0.62x, absolute spread ~0.98), but (i) the switch point is hard-coded and (ii) MAE at h720 is 1.29x B. D1-D4 denoisers (noise or B+noise start) did not move the distribution (rollout marg 2.2-3.1x B for noise start; ~1.0-1.1x B for B+noise start). Can a denoiser that starts FROM the hand-off-type source and is trained on exactly the inputs it sees at inference learn when to trust B and when to rely on the surrogate, so that it keeps the hand-off's distribution while lowering its MAE cost (and without a hand-coded switch)?

CORRECTION to my earlier message (2026-11-27): I wrote that hand-off has a "bad spread error (3.25x B)". That was a misreading: 3.25x is hand-off's spread RATIO relative to B's, B under-spreads; hand-off's absolute spread is ~0.98 (ideal 1). So the repair target is MAE / seam / adaptivity of the switch, not spread.

## Inference-matched design (what "matched" means here)
Per 128-step chunk at inference: context h (last 512, generated history), B forecast Bf(h) (frozen RP_S_C seed 0), source chunk src = first 128 steps of an IAAFT surrogate of h (random seed per call), hist = last 64 context steps relative to last value. Net sees (hist, Bf, src), outputs the chunk (all relative to last context value; context-sd units).
Training data are produced by running this pipeline on windows B never trained on: RO-train windows 2000..7999 (B used 0..1999 and early-stopped on stop-windows 0..399), 3 chunks each, history drift = B's own chain (chunk k+1 context slides in B's forecast), 2 independent IAAFT sources per chunk (random pick per step). Held-out set for early stopping = RO-stop windows 400..1399 (3 chunks each). Early stopping rule as D3 (EVEVERY 250, patience 8, min 1000, max 12000; held-out loss binned by noise level / time; EMA weights; selection never uses evaluation windows).
Known remaining mismatch (stated, not fixed in M1): history drift in training is B-chain, at inference it is the pipeline's own output (DAgger round 2 is a contingent follow-up, only if M1 shows promise).

## Arms (fixed now, no tuning)
- M_EDM: time-domain transformer (D4 T-Trans architecture), EDM preconditioning, trained on truth + sigma*noise (sigma ~ exp(-1+1.4N)), extra conditioning = Bf and src. Sampler: start x = src + 1.0*noise, 6 Heun steps, Karras rho=7, sigma 1.0 -> 0.02. (Residual mismatch: start is src+noise, not truth+noise.)
- M_FM: same transformer body, flow-matching/rectified-flow bridge: x_t = (1-t) src + t truth, target velocity truth - src, t ~ U(0,1), conditioning Bf, hist (src enters as the start state and as an input). Sampler: deterministic ODE from src, 6 Heun steps over t in [0,1]. Exactly matched start; no sigma choice. No noise term (diversity comes from the random src).
- Controls: B chain, hand-off_B, boot (existing rows, dn_chaos/dn_rows.csv); SRC = chain of pure IAAFT chunks (no net, no B) to show what the surrogate alone gives; teacher-forced IAAFT chunk and same-system other-window floor (existing: marg 0.32 / 0.30).
- Evaluation: 504 windows, 6 chained chunks = 768 steps, 4 rollouts per arm (different IAAFT/sampler seeds), metrics as before; ratios to B per series, geometric mean, series-bootstrap 95% CI (2000 resamples). Also teacher-forced chunks 1-6 (real context, TF B) with chunk metrics (marg, mae, spread, first-step offset). Reported with wall-clock per arm (inference cost).

## Pre-registered readings (rollouts, ratios to B unless stated)
- M-DIST (distribution kept): marg ratio <= 0.40 AND |log(spread)| <= 0.25 (absolute spread 0.78-1.28). Hand-off reference 0.23 / ~0.98.
- M-MAE (cost reduced): MAE h720 ratio <= 1.15 (hand-off 1.29) AND MAE h96 ratio <= 1.05 (hand-off 1.00).
- M-PASS = M-DIST and M-MAE. M-DIST-ONLY = M-DIST holds, M-MAE fails (net matches hand-off but adds nothing). M-PARTIAL = marg ratio in (0.40, 0.80] with CI upper bound < 1.0 (moves distribution, less than hand-off). M-FAIL = marg CI includes 1 or worse than B.
- Net-adds-something: M arm beats SRC chain on MAE h336/h720 at similar marg. If SRC chain alone already meets M-DIST, then M-DIST says nothing about the net.
- FORM comparison: EDM vs FM judged only if they differ clearly (marg ratios differing by >25% with non-overlapping CIs); otherwise "no evidence the formulation matters" (single seed).
- Teacher-forced (chunks 3-6): reported against B 0.261/0.401 (marg/MAE), IAAFT 0.32, floor 0.30/1.006; not a pass criterion (rollouts are).
- Early-stop quirk (relative improvement <0.5% is not adopted) applies to both arms equally.

## Alternatives and what each outcome would mean (to be re-evaluated against numbers)
If M-PASS: the net learns an adaptive hand-off (alt: it merely learned a fixed time-in-chunk blend of Bf and src; check per-chunk/per-step blend weights and per-series behaviour; alt: gain comes from src, not from learning; compare SRC).
If M-DIST-ONLY: the net reproduces the surrogate's statistics but cannot use B better than the hard switch (alt: B's info in chunks 2-3 is negligible after chaos; alt: MAE floor of an unpredictable sample is ~sqrt(2) x best-mean-forecast, so ~1.29 may be unavoidable for any sample-based arm).
If M-FAIL/PARTIAL: net error or the B-chain drift mismatch destroys the surrogate's statistics (alt: undertrained/early-stopped small net; alt: training/inference history mismatch -> DAgger round).
Confidence prior (before data): medium that M_EDM/M_FM reach M-DIST (src provides statistics; net only needs not to damage it), low that M-MAE is reached (inherent MAE floor for sampling arms).

## Not in M1
Second seed; DAgger round 2; non-chaotic types; Chronos; learning the switch with a gate; held-out-series generalisation test (eval series are dev series not used in training, as before).
