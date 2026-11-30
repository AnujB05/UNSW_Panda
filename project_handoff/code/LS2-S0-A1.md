# LS2 step S0 findings + amendment A1 (CPU-only compute). Written before any D training number
Date 2026-11-27. Script dn_ls0.py (scores in dn_ls_scores.py), 600 observations, K=16 ensemble members, length 384, unconditional test (obs ~ true process; forecast = independent true draws vs IAAFT / shuffled copies of fresh true draws). Run in the cloud container (numpy/torch CPU), 46 s. Output results_confirm13/ls/s0_rows.csv.

## S0 observations (delta = mean score of wrong process - mean score of true process; OK = bootstrap 95% CI > 0)
| pair | CRPS | patch ES (4 scales) | full-path ES | kernel raw | kernel all (raw+diff+pool8) | variogram | hand-set stats A (1 draw) |
|---|---|---|---|---|---|---|---|
| saw vs IAAFT (same marginal, ~same spectrum) | no | OK (rel 0.5%) | no | no | no | OK (rel 4.3%) | no (negative) |
| Lorenz vs IAAFT | no | no | no | no | no | OK (rel 0.9%) | no (negative, CI excludes 0: A rates the surrogate BETTER) |
| AR(1) vs time-shuffled (spectrum differs) | no (same marginal, as expected) | OK (1.1%) | no | OK (0.3%) | OK (13.9%) | OK (21.8%) | OK (69.5%) |
Relative gaps are small for every score on the dependence-only pairs (<= 5%; <= 1% for most).

## Reading against the pre-registered S0 rule (my interpretation stated now)
- The rule: premise "scores see joint structure at this length" fails if kernel/variogram do not separate (i) saw-vs-IAAFT and (iii) Lorenz-vs-IAAFT while A does not either. Observed: the variogram score separates both; the kernel scores (as specified, one global median-heuristic bandwidth set) separate neither; A separates neither and even prefers the surrogate on Lorenz.
- Consequence: D5 (CRPS + kernel + variogram) stays a primary arm because the variogram term carries it; D4 (CRPS + kernel without variogram) is exploratory (S0 gives no support for the kernel term at this n and bandwidth). The pure statistics loss D6 cannot, by construction, tell a surrogate from the true process.
- Not established: whether the tiny score gaps give a usable training signal with one realisation per context; whether another kernel/bandwidth would separate (not tuned: tuning on synthetic data is allowed but I did not do it, to avoid adding a degree of freedom before the screening); results are unconditional, length 384, K=16.
- Alternative readings: kernel mixture is concentrated (score ~0.24 for all processes: distances large relative to bandwidth in 384 dimensions, consistent with the reported concentration issue); the surrogate pair is deliberately hard (IAAFT preserves marginal and spectrum); variogram's lag structure happens to target the time-asymmetric/phase-coupling structure that IAAFT destroys.

## Amendment A1 (CPU-only laptop; applies to LS2 before any D result)
Reason: compute is CPU only, so the pre-registered capacity ladder and 30000-step cap are not feasible (estimated 10+ s/step for the ~2.5M model with K=8 draws).
- Tokens of 32 steps (16 context, 24 B-rollout, 12 tail tokens); K samples share the encoder and differ only in the decoder noise. Capacity ladder S (d=96, 2 layers, ~0.2M), M (d=128, 3 layers, ~0.6M), L (d=192, 4 layers, ~1.8M); screening at M; the capacity rule (grow if train~stop within 5% and stop loss still falling; regularise if gap > 15%) is unchanged.
- Steps: cap 8000 (not 30000), batch 64 inputs x K=8, fp32; all other optimisation practice as pre-registered (AdamW, warmup + cosine, wd 0.05, clipping 1.0, EMA 0.999, dropout 0.1, sign-flip/rescale augmentation, stop evaluation every 500 steps, patience 12).
- Pool per type: 8000 train windows + 2000 stop windows (B-chain compute on CPU: the 6000-window, 1-chunk chain took ~300-440 s in M1).
- Arms and readings unchanged. D3 (full-path energy) stays as the LS-ENERGY-WEAK comparator. A speed benchmark will be logged before training; if a step takes > 1.5 s at M, capacity or K is reduced further and reported.
- Everything above is a compute-driven reduction, not a tuning to results; it makes a null result at this scale more likely, which will be stated with any LS-NULL reading.
