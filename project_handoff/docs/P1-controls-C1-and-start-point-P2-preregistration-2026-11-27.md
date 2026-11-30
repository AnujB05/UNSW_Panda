# C1 (what carries P1's gain) and P2 (projection start point): pre-registration, written BEFORE any C1/P2 number
Date 2026-11-27. Dev T1 chaotic, 42 series / 504 windows, 768 steps; no training; test split untouched. Follows G1-P1-findings-2026-11-27 (P1_Bphase: mae720 1.13x B, marg 0.19x B, spread 0.98; random-phase control 1.29x / 0.19x).

## Correction to my G1/P1 write-up
In the projection, the target amplitude spectrum and marginal come from the CONTEXT; only the initial PHASES of the starting state come from B's tail (B's amplitude is discarded in the first irfft). So my alternative (2) "gain by shrinkage toward B's amplitude-smoothed tail" is largely excluded by construction; what remains: (1) B's phases carry window-specific information, (3) the gain is concentrated at the seam (first tail steps), or (4) the final rank-remap/iteration order preserves coarse ordering from B (a generic structure, not information about this window).

## Questions
Q-C1a: is the gain window-specific phase information? Q-C1b: is B needed, or are Panda's own phases enough (matters for the corrector story)? Q-C1c: where in the tail does the gain live (seam vs persistent)? Q-P2: how does the B-phase projection behave if started earlier/later than 384?

## C1 design (all arms: B chain for 384 steps, then 384-step tail = project(init, context, 40 iterations) as in dn_chaos6; same eval, ratios to B, series bootstrap)
- C1_B: B-tail phases (= existing P1_Bphase, recomputed).
- C1_Panda: phases of Panda's own chained tail (Panda chain cached, steps 384-768).
- C1_shuffle: B tail of a different window of the SAME series (cyclic shift of windows within series).
- C1_rand: random phases (existing control).
Extra metrics: MAE over horizon bins [384,512), [512,640), [640,768) (per-window, series means), and per-window Pearson correlation between tail and truth in each bin.
Readings: PHASE-INFO if C1_B beats C1_rand AND C1_shuffle on mae720 with CIs disjoint, and C1_shuffle within 3% of C1_rand (3% = noise convention). B-NEEDED if C1_B beats C1_Panda on mae720 with disjoint CIs; PANDA-ENOUGH if within 3% or Panda better. PERSISTENT if the C1_B-vs-C1_rand MAE gain in the last bin is >= 40% of the gain in the first bin; SEAM-ONLY if < 40%. (Thresholds fixed now; heuristic.)

## P2 design
B-phase projection started at s in {128, 256, 384, 512} (B chain for s steps, then project B's chain tail from s to 768; target statistics from the context rescaled to length 768-s as before). Matching random-phase control at each s. Report all s: marg, psd, spread, MAE 96/336/720 ratios to B. M-DIST (marg <= 0.40, |log spread| <= 0.25) and M-MAE (mae720 <= 1.15, mae96 <= 1.05) flags per s. No best-s claim (selection on eval windows is optimistic); a pattern across s is the finding.
Readings: P2-MONOTONE if marg rises and MAE falls as s increases (same trade-off as hand-off), P2-FLAT if the B-phase gain over the control is similar (+-0.05 mae720 ratio) at all s (information is not horizon-limited in this range).

## Caveats stated now
Dev chaotic only; one projection family (IAAFT-type); length/spectrum rescaling approximate; surrogate noise only in controls; the seam is not smoothed; context stationarity assumed.

## Contingent, NOT pre-registered in detail: learned projection denoiser (L1)
Only if C1 shows PHASE-INFO: a denoiser whose start state is B's tail, conditioned on context statistics (quantiles, log-Welch spectrum), trained with held-out B tails on windows B never saw (M1-style matched data). Value only where an explicit projection is unavailable or wrong (non-stationary/non-chaotic series), so the first step is to test P1 on non-chaotic dev data (does the projection help or hurt there?) before training anything.
