# Suite run manifest (launched 2026-11-24 ~09:54 Sydney, laptop, suite_master.bat)

Rules and design: Suite-component-design-freeze-v2.1, Oracle-router-design-DRAFT-v1, Outside-review-3-triage-and-design-v2 (all written before any suite number). This file only records what was run.

## Queue (sequential, logs in results_confirm13/suite_*.log, results in results_confirm13/suite/)
1. exp0 – linear residual-structure probe with permutation test (exp0_rows.csv). NOTE: this first run used a buggy weather split (weather excluded from T3 because 12/4/4-month-equivalent split exceeds its ~1 year of rows); T3 = ETT x4 only in this run. Rerun needed (`SUITE_STAGE=exp0 python suite.py`). Also the printed perm_p is the fraction of shuffled-input probes at least as good as the real probe, so SMALL is NOT "significant" in the usual sense when gain<0; read gain vs perm_gain_mean.
2. NP pilot: arms S:T1, S:T2, S:T3, P (pooled, no id), PID (FiLM type embedding), SH (shared encoder + per-type heads), seeds 0,1 -> rows_NP.csv.
3. PBIG (pooled, d=128, 4 layers, capacity control), seed 0 -> rows_NP.csv.
4. CP pilot (Panda forecast; builds Panda caches, ~100k windows, ~2 h): same arms/seeds -> rows_CP.csv.

## Fixed settings (identical across arms)
- Output form y = last + G(x) + Delta; G = closed-form ridge fit on the arm's own training windows (alpha on 15% holdout); NP: Delta(x); CP: Delta(x, F - G(x)).
- Net: V4Net d=96, 3 layers, patch 16, L1, AdamW lr 1e-3 cosine over cap 8000 with 200-step warmup, EMA, batch 128 (equal per-type sampling in pooled arms = P_eq), plateau stop on held-out STOP windows (eval every 500, patience 1000), 30000 train windows per type, per-window normalisation, clip +-8.
- Types: T1 chaotic (pool 'pretrain' train / 'val' stop / pool_dev eval, 42 systems); T2 non-chaotic synthetic (pool_nc, 6 base families train/stop by time split, 4 held-out families eval); T3 real (ETT x4 + weather; train/stop/eval = first/next/last segment). Weather split after fix: 60/20/20 of rows (~1 yr).
- Read-out: teacher-forced first chunk (h128) MAE, per held-out series, aggregated per type; cross-evaluation matrix = every trained arm scored on all 3 types' held-out sets. References: hold, pooled ridge G, raw Panda (CP stage only).
- Dry-run (600 windows, tiny caps): NP and CP (stand-in forecast) paths run end-to-end; numbers meaningless.

## Not yet in the queue (planned)
P_all vs P_eq, third seed, oracle/practical router, routing regret, forecast-sensitivity counterfactuals (F -> G, within-type shuffle), chained long-horizon rollouts, Chronos replication, denoising factor.

## Caveats pre-stated
ETT/weather split is time-based on the same channels (exploratory); weather has only ~1 year; T1 eval systems are dev systems (test split untouched); Exp 0 is linear only.
