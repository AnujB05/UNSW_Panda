# Curve analysis + single-system control v2 (corrected) — findings, 2026-11-23

This doc REPLACES the earlier version of this file. The first single-system control (v1) was invalid (held-out dt shift for Rabinovich/SprottH; exact duplicate trajectories between Bouali level 1 and level 9, so A1's strong v1 result was memorisation). Details and scope: claude/CORRECTION-single-system-split-confound-2026-11-23.md. All single-system numbers below are v2 (level-matched, duplicate-free split).

Questions: (1) is the confirm13 null (v4 context-only net does not use context beyond spectrum/marginal on chaotic dev systems) a size or training-length handicap? (2) does the same net use context when trained on ONE system, and is the headroom there at all?
Sizes: confirm13 used 0.25M params and 3000 steps. The curve extends the same net to 12000 steps and adds a 1.25M net (d=192, 4 layers) to 6000 steps.
Setup: context-only model, EMA weights, one seed per arm, k=1, fair CRPS. Ratio true/surr = CRPS(true context)/CRPS(IAAFT surrogate of context) (below 1 beats the surrogate); true/shuf = CRPS(true)/CRPS(context of another series) (primary check for genuine context use). Files: curve_S.csv, curve_L.csv, single2_s0_*.csv.

## 1. Observations
### 1a. Curve (dev = 12 never-trained systems; seen = 12 pretraining systems), h32 true/surr | dev true/shuf
- S 0.25M: step 500 0.889 | 0.891; 3000 0.872 | 0.873; 6000 0.889 | 0.913; 12000 0.891 | 0.930. Seen true/surr 1.038 -> 0.971.
- L 1.25M: step 500 0.912 | 0.901; 3000 0.890 | 0.921; 6000 0.864 | 0.901. Seen 1.033 -> 0.986.
- h128: dev true/surr 1.02–1.07 (never clearly below 1); seen ~1.10 for all snapshots, both sizes.
- Training loss fell steadily while dev ratios did not. L vs S at equal steps: within +-0.02.
### 1b. Single-system control v2, step 4000, h32, in-system (held-out trajectories spread over sampling levels 1/3/9), true/surr | true/shuf (all levels; per level 1/3/9 in brackets)
- A1 Bouali: 0.959 | 0.772 (true/surr 0.951/0.824/0.952; true/shuf 0.814/0.659/0.873).
- A2 Rabinovich: 0.904 | 1.023 (true/surr 0.644/0.762/1.160; true/shuf 0.661/1.152/1.019).
- A3 SprottH: 1.154 | 0.946 (true/surr 1.363/1.000/1.115; true/shuf 0.969/0.661/1.032).
- P3 pooled on the three, evaluated per system: Bouali 1.072 | 0.919; Rabinovich 0.943 | 1.088 (level 1: 0.655 | 0.759); SprottH 1.121 | 0.875.
- Cross-system (single-system model on another system): true/surr 0.875–1.35; the lowest is A3 (trained on SprottH) on Rabinovich 0.875 (true/shuf 0.954), i.e. as good as A2's in-system 0.904.
- Oracle headroom (analog forecast from the same system's training trajectories, K=8, no net): h32 true/surr Bouali 0.064, Rabinovich 0.415, SprottH 0.178; h128 0.180/0.864/0.580.
- Trajectory counts: 24 per system (19 train, 5 held out), about 24 held-out series per system; one seed.

## 2. Pre-stated readings vs outcome
- C1 (size/steps handicap): NOT met. Dev h32 0.889 -> 0.891 over 500 -> 12000 steps (needs a drop >=0.10); L within +-0.02 of S at equal steps.
- C2 (transfer failure): NOT cleanly met/undetermined (seen and dev differ in windowing; seen improves ~0.06).
- C3 (neither axis helps in this range): consistent with the data.
- R1 (>=2 of 3 single-system models in-system <=0.90 on BOTH h32 ratios at step 4000): NOT met. A1 0.959 | 0.772; A2 0.904 | 1.023; A3 1.154 | 0.946.
- R2 (the v1 A2/A3 failure was the dt shift if v2 ratios >=0.10 lower): mixed/not clearly. A2 true/surr 1.077 -> 0.904 but true/shuf 0.939 -> 1.023; A3 0.910 -> 1.154 (worse). v1 numbers are not reliable for comparison.
- R3 (headroom exists if oracle <=0.90): MET at h32 on all three (0.06/0.42/0.18); little headroom for Rabinovich at h128 (0.86).
- R4 (pooling cost: P3 >=0.05 above the matching single arm on >=2 of 3): NOT met. Bouali +0.113, Rabinovich +0.039, SprottH -0.033.

## 3. Inference (labelled) and what is not established
- Inference: at 0.25M params / <=12k steps, a context-only denoising net does not beat the spectral surrogate in a way that is attributable to dynamics, on dev (pooled) or when trained on one system. The pooled and single-system nulls agree. Medium confidence for "not a size/steps effect in this range" (flat curves, two sizes, 12k steps); one seed.
- Observation with an alternative explanation: A2's true/surr 0.904 comes with true/shuf 1.02 (no context sensitivity), and A3 trained on SprottH scores 0.875 on Rabinovich. So A2's gain over the surrogate on Rabinovich is not evidence of learned dynamics: candidates are (a) scale/anchoring/marginal use, (b) the IAAFT surrogate being a weak baseline on Rabinovich, (c) level-dependent effects below.
- Observation: results depend strongly on sampling level. A2 at level 1 (dt 0.027, h32 ~ 0.25 Lyapunov times): true/surr 0.644 and true/shuf 0.661 — real context use; at level 9 (h32 ~ 1.9 Lyapunov times): 1.160 | 1.019. A1 is best at level 3 (0.824 | 0.659); A3 is worst at level 1. One candidate explanation: how predictable h32 is in Lyapunov time determines how much context can help (this is a hypothesis; not tested with a matched-Lyapunov-time design, and A3's pattern does not follow it: worst at the finest level).
- Not established: whether a larger or longer-trained or differently-trained model would use the context (largest net 1.25M, longest 12k steps, one seed); whether the denoising objective is the limit; that the oracle's gain is reachable by a net; any claim about Panda or chaos in general.
- Large unexplained gap: oracle 0.06–0.42 vs nets 0.90–1.15 at h32. The oracle sees the same system's training trajectories at inference (non-parametric), the nets must compress them into weights in 4000 steps.

## 4. Confidence
- Medium: more size or steps (0.25M -> 1.25M, 3k -> 12k) does not move the dev context-use signal.
- Low-medium: the single-system nulls are real (one seed, ~24 held-out series per system, per-level splits have only a few series each).
- Low: any mechanism claim (dynamics vs scale/anchoring vs weak surrogate vs Lyapunov-time effect).

## 5. What would change the conclusion / next experiments (ranked)
1. Objective swap: direct next-patch regression on the same net/data/split (is it the denoising objective?).
2. Second and third seed for A1 and A2 (is the level pattern real?), plus a Lyapunov-time-matched evaluation (hold the horizon in Lyapunov times fixed across levels).
3. Perturbed-parameter Bouali held-out (dynamics vs system recognition) — only meaningful once item 1/2 show real context use.
4. Duplicate/leak audit of every bank and eval set (DequanLi and Tsucs2 L1/L9 duplicates unverified).
5. A much larger net (>=5M) on cloud/Kaggle only if a size trend appears; none seen here.

## 6. Caveats
Cosine LR runs to the total step count so intermediate snapshots are at higher LR; EMA weights; analog oracle is a crude proxy (library normalised per trajectory, query by its own 512-sample window); true/surr < 1 can come from scale alone; one seed.
