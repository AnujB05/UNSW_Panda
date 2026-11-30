# LS2 amendment A2 (implementation details fixed before any D training number)
Date 2026-11-27. Applies to Loss-comparison-LS2-proper-scores-preregistration and amendment A1. Written after the training script was tested on synthetic data only (no real-data D result exists).

## Deviations from the pre-registered recipe (all stated now)
1. **Augmentation dropped.** Sign flip and positive rescale were pre-registered. They are invalid here: B's 768-step rollouts are precomputed and B is not sign/scale-equivariant, so flipped inputs would not match what B outputs at inference (training would no longer match inference). No augmentation is used.
2. **Variogram pairs:** 64 random start positions per lag, re-drawn every training step (as pre-registered); evaluation and stop-loss use a fixed seed-0 set.
3. **D1** (pointwise baseline) uses an unweighted mean L1 over the 384-step tail; **D6** (hand-set statistics) uses the decayed weight w_t = exp(-t/96) on its L1 term, as pre-registered. Both are deterministic (K=1, no noise).
4. **Network (M, 0.69M parameters):** 32-step tokens; 2-layer encoder over 16 context + 24 B-rollout tokens; 1-layer decoder over 12 tail tokens that also receive B's tail tokens and a 16-dim noise vector per token; the K draws share the encoder. Output = B tail + zero-initialised residual. Dropout 0.1.
5. **Stop evaluation** uses the first 600 stop windows per type (not all 2000) with a fixed noise seed, every 500 steps; best EMA checkpoint by the arm's own stop loss, patience 12 evaluations.
6. **Eval sets and B chains** are exactly those of L1 (same windows, same B seed 0); references B, P1_ctx and P1_c256 are recomputed in the same script with the same projection code.
7. Training-pool score normalisers (value of each score at B's tail, 1500 windows) and kernel bandwidth scales (one global median-heuristic value per representation, pooled over types) are computed once from the training pool.

## Honest caveat added about the real-data eval sets (E, W)
The ETT and weather eval windows are the final time segments of the standard splits (ETT: the last 4 months; weather: the last 20% of rows). They have been used repeatedly across the whole project, and design choices (for example the last-256 window) were made after seeing results on them. So E and W numbers are NOT clean held-out; they are exploratory and subject to adaptive overfitting. The chaotic eval systems are dev systems with a separate untouched test split. The B-unseen stop windows (from the validation segments) are used only for early stopping.
