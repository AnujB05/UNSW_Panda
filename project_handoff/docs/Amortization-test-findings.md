# Amortization test (final document's pillar 2): shared backbone + per-system additions

Pool (trained jointly, 18k steps, 1.13M params, per-system embedding + per-system prior std): lorenz63@0.01, rossler@0.05, torus.
Held-out (never seen): lorenz63@0.02, rossler@0.1. Same MLP predictors and test sets as the toy suite; sigma0 = specialist's validation-selected value (not re-tuned).
Not pre-registered (exploratory, run after the toy suite). One seed, 64 test trajectories, 1 backbone.

## Observed
* In-pool: shared model ~ specialist. Late NND (real=1): lorenz 1.47 vs 1.45, rossler 1.07 vs 0.96, torus 1.02 vs 0.99; late MAE within 6%.
* Held-out zero-shot (mean embedding): lorenz@0.02 NND 1.65 (specialist 1.21, none 3.13), but MAE c1-2 gets worse (0.79 vs none 0.51); rossler@0.1 NND 20.9 (none 3.9): harmful.
* Held-out, embedding-only adaptation (the "small addition"): fails; training loss collapses to the Wiener value (~1.0). NND 16-19 in 3 of 4 cases.
* FiLM-layer adaptation: partial (rossler@0.1 NND 6.5, worse than none 3.9; lorenz@0.02 3.7-5.3).
* Full fine-tune from the shared backbone: recovers specialist quality with 3 trajectories (NND 1.16-1.31).
* BUT a specialist trained from scratch on the same 3 trajectories is as good or better (NND 0.94-1.11, c1-2 MAE equal or better).

## Interpretation (confidence)
* Joint training across systems costs little in-pool: **medium** (3 systems, 1 seed).
* An 8-dim system embedding is too weak to adapt to unseen dynamics: **medium-high** (embedding-only reaches only the Wiener-level loss, a clean signature).
* The shared backbone gives no demonstrated benefit over scratch training in this setting: **medium**. Alternative explanations: (1) 3 trajectories (~7k samples, many overlapping windows) are already enough for 2-D/3-D systems, so the regime where transfer helps (very few samples) is not reached; (2) the pool (3 systems) is too small/too different (lorenz+rossler+torus) for a transferable representation; (3) larger/longer shared training might help. Not tested: n<3, bigger pool, other adapter types (LoRA).
* So the document's claim "one shared model plus small cheap additions" is NOT supported by this test as implemented; the "shared, in-pool" half is.
