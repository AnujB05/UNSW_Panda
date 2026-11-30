# LS2: proper-scoring-rule corrector D, loss comparison with solid training. Pre-registration, written BEFORE any LS2 number (supersedes LS1 design; LS1 doc kept for history)
Date 2026-11-27. Dev data only; test split untouched. Seed 0 for screening. Follows LS1 and an outside review (ChatGPT, triaged in chat 2026-11-27: accepted = proper scores incl. kernel + variogram, fair estimators, median readout for MAE, conditioning on the whole B rollout, out-of-sample B concern, context ablations, leave-type-out; not accepted as-is = "kernel+variogram is the best loss" (theory only, untested here), adding a gate and constrained optimisation in the first screening).

## Question and aim (kept broad)
One mechanism for any series type: regression stage B, then D that turns B's rollout into a draw from the conditional distribution of the true future (context, B rollout), so the metric that matters improves (distribution for chaotic; MAE + distribution for non-chaotic) and the others are not harmed, with no per-type rule or label at inference. LS2 asks only the first sub-question: which loss family lets a learned D reach that at this data scale, compared with fixed projection. Generality (leave-type-out, non-stationary family, Chronos) is a separate stage with its own pre-registration; nothing here claims generality.
Hypotheses (none established): H1 a proper scoring rule that sees joint structure (kernel/variogram) is the bottleneck fix; H2 any reasonable loss works, data/B-shift is the bottleneck; H3 D just learns the projection (copy context statistics); H4 architecture/capacity is the bottleneck.

## Step S0 (gate, before any training): do the scores see dependence?
Synthetic pairs with the SAME marginal and SAME power spectrum but different dependence: (i) a nonlinear/time-asymmetric process vs its IAAFT surrogate, (ii) AR(1)-like process vs the same values randomly shuffled in time (spectrum differs: control), (iii) Lorenz x-component vs its IAAFT surrogate (length 384). For n=2000 draws: expected score of the TRUE process vs the WRONG process under: patch energy (scales 1/16/64/256), full-path energy, full-path kernel score (mixture RBF), variogram score, CRPS, and the hand-set statistics loss (A). S0-OK for a score on a pair if the true process gets the lower mean score with paired-bootstrap 95% CI excluding 0; report the relative gap. If the kernel/variogram scores do not separate (i) and (iii) while A does not either, the premise "they see joint structure at this length" is not supported and D4/D5 are demoted to exploratory.

## Data and B-shift handling
B = RP_S_{C,E,W} seed 0, chain of 128-step chunks, hand-off at 384 as in P1: D produces steps 385-768, conditioned on context (512) and the WHOLE B 768-step rollout (including the unchanged prefix).
Pool: per type 20000 train windows (512 + 768 truth) from the existing lane training series with B chains computed; 2000 stop windows from the va series (B did not train on them; B used them only for its own early stopping). Effective independent data is bounded by series length (overlapping windows); more windows do not add independent data (stated caveat).
B-shift diagnostic (reported before any D result): B mae at h96/h336/h720 and B spread on train-pool vs stop windows. Rule: if B's train-pool MAE h720 is < 0.90 x its stop-window MAE on any type (B is optimistic in-sample), run a 2-fold cross-fitted B (series-level split) for D's training inputs before any claim of superiority; D arms are still reported.
Inputs normalised in context mean/sd units per series (as everywhere). Univariate per channel.

## Network and training practice (fixed now)
Patch transformer (16-step tokens: 32 context, 48 B-rollout, 24 tail tokens + 24 output tokens), pre-norm, GELU, learned positional embeddings, noise z (16-dim per output token) for stochastic arms. Output = B tail + Delta, last layer zero-init (untrained = identity).
Size ladder (capacity is a measured choice, not a guess): S (d=96, 3 layers, ~0.4M), M (d=192, 4 layers, ~2.5M), L (d=256, 6 layers, ~7M). Screening at M.
Optimisation: AdamW (lr 5e-4 peak, betas 0.9/0.95, weight decay 0.05 on weights, none on norms/biases), 500-step linear warmup then cosine decay to 1e-5, batch 128 inputs x K=8 samples (stochastic arms), gradient clipping 1.0, bf16 autocast where on GPU (scores in fp32), EMA of weights (0.999) used for eval, dropout 0.1, augmentation: random sign flip and positive rescale of a series (the loss is in context-sd units so this should be neutral; documented not tuned), max 30000 steps, stop-set evaluation every 500 steps with the EMA model, best checkpoint by the arm's own stop loss and patience 12 evaluations; fixed seed; deterministic data sampling logged.
Capacity/step rule (pre-registered): for the best arm at M, if train loss is within 5% of stop loss and stop loss still falling at the cap, go to L (and/or double the cap); if the gap exceeds 15%, change regularisation/data (not capacity) and report. Report train and stop curves for every arm.
Training matches inference: D is always trained on B's own actual rollouts (not synthetic noising); one forward pass at inference; K draws at eval.

## Loss arms (all weights fixed now; no tuning on eval)
Scores are computed on the 384-step tail in context-sd units with fair finite-ensemble estimators (diagonal excluded).
- D0 identity (= B). D1 pointwise L1, deterministic (reproduce the failure).
- D2 CRPS + multi-scale patch energy (scales 1/16/64/256, stride w/2, normalised by sqrt(w)).
- D3 CRPS + full-path energy score (tail as one 384-vector).
- D4 CRPS + kernel score on the full path: mixture of RBF kernels with bandwidths {0.25,0.5,1,2,4} x s, s = global median pairwise distance of truth tails in the training pool (computed once, one value for all types; no per-type bandwidth); plus the same kernel on first differences and on 8x average-pooled path as auxiliary terms (equal weights).
- D5 D4 + variogram score (p=0.5; lags {1,2,4,8,16,32,64,128,256}; 64 random pairs per lag per sample; expectation from the K draws).
- D6 hand-set statistics loss (L = weighted L1 (w_t = exp(-t/96)) + W1 marginal + log-PSD, deterministic).
Each score term is divided by its value at B (K identical copies of B's tail) on the training pool, so terms are O(1); weights 1:1:1 across CRPS : kernel : variogram. Not tuned.
References computed in the same run: B, P1_ctx (projection full context), P1_c256 (exploratory).

## Evaluation
Same 768 rollouts and sets as L1 (T1 504 windows/42 series; ETTh1/h2/m1/m2 56 each; weather 168). Stochastic arms: SINGLE draw (distribution metrics), MEDIAN of K=16 draws (MAE). Metrics via gap_check.metrics (MAE h96/192/336/720, spread, psd, marg), ratios to B, geometric mean over series, series-bootstrap 95% CIs (2000), effects <3% = noise.
Proper-score diagnostics on eval (K=16 draws; for all arms incl. deterministic as point mass): CRPS, full-path energy, kernel score, variogram score (all fair estimators).
Clean probes not in any loss: P-INC (W1 of sorted first differences), P-ABS (autocorrelation of |x-mean| lags 1-32), VPT (chaotic). P-AC (autocorrelation of x) is spectrum-equivalent, reported but not clean for D6.
Diversity = std over 16 draws of the tail / truth tail sd.

## Pre-registered readings (per type C, E, W)
- S0-OK as above (decides whether D4/D5 count as primary).
- LS-DIST: C: marg <= 0.40 x B and |log spread| <= 0.25. E, W: psd <= 0.8 x B or |log spread| smaller than B's by >= 0.15, with marg <= 1.0 x B. (single draw)
- LS-MAE: C: mae720 <= 1.15 and mae96 <= 1.05. E, W: mae at h96/192/336/720 all <= 1.03 x B. (median-of-16; deterministic arms their own output)
- LS-VS-PROJ: TIE if no distribution metric (psd, marg, |log spread|) worse than P1_ctx by > 10% and no MAE worse by > 2%; BETTER if TIE and (a distribution metric improves >= 10% or a MAE improves >= 3%); WORSE otherwise.
- LS-PASS: some arm meets LS-DIST and LS-MAE on all three types, LS-VS-PROJ TIE-or-BETTER on all three and BETTER on >= 1. LS-PARTIAL: LS-DIST and LS-MAE on >= 2 types. LS-NULL: no learned arm LS-VS-PROJ TIE on >= 2 types.
- LS-FAMILY: JOINT-WINS if D5 is >= every other arm in number of types meeting LS-DIST+LS-MAE and (strictly more on >= 1 type, or both clean probes >= 10% better than D2 and D6 on >= 2 types). SIMPLE-WINS if D2 or D6 beats D5 under the mirror rule. LS-TIE otherwise.
- LS-ENERGY-WEAK: D4 beats D3 by >= 10% on variogram score or P-ABS in >= 2 types (supports the reported high-dimensional weakness of energy score).
- LS-STATTERM-NEEDED: D6 beats D1 by >= 20% on psd or marg in >= 2 types (sanity).
- LS-GOODHART: D6 beats D5 on marg and psd but D5 beats D6 on both clean probes by >= 10% in >= 2 types.
- LS-DATA (capacity/data): applies the capacity/step rule above; reports whether L changes any reading by >= 10%.
- LS-NOTPROJ (for the best arm only): per series, Pearson correlation between (D - B) and (P1_ctx - B) on the tail; NOT-PROJECTION if median correlation < 0.7; COPIES-PROJECTION if > 0.9.
- LS-CONTEXT (best arm, retrained): D-context (no B rollout), D-base (no context), D-shuffled (B rollout from another window). B-INFO-USED if D-context is worse than full on mae96 or mae192 by >= 3%; CONTEXT-USED if D-base is worse than full on psd/marg by >= 10% on >= 2 types.
- LS-MAE-COST (observation): single-draw / median mae720 ratio per stochastic arm and type.
- LS-COLLAPSE: diversity < 0.1 on >= 2 types.
Priors stated now: S0 kernel/variogram separate (i) and (iii) 70%; LS-PASS 20%; LS-PARTIAL 35%; LS-NULL 30%; JOINT-WINS 35%, SIMPLE-WINS 30%, TIE 35%; LS-ENERGY-WEAK 45%; LS-STATTERM-NEEDED 75%; LS-GOODHART 25%; LS-DATA: L beats M by >= 10% 25%; COPIES-PROJECTION 30%; B-shift rule triggered 40%.

## Decision rules for the next step (fixed now)
- LS-PASS or JOINT-WINS: 3 seeds for the finalist(s) (one seed only screens), then Stage 2: leave-type-out, a synthetic non-stationary family (level shift, trend change, regime switch), identity-gate and constrained-MAE arms; separate pre-registration first.
- SIMPLE-WINS: study weights and the in-loss/probe gap before any generality test.
- LS-NULL: report that no learned loss beat fixed projection at this data scale; next is B-shift (cross-fit) and data scale, not another loss.

## Caveats stated now
One seed for screening; mixed training only (no generality claim); in-sample B tails on the training pool (rule above); gate, constrained optimisation and conditional diffusion/flow not in this stage; kernel bandwidths from one global median heuristic (a design choice that may hurt on some types); K=8 training / 16 eval samples; CRPS and kernel estimators fair but finite-sample; univariate only (cross-channel coupling untested); probe statistics chosen before numbers; ETT/weather eval windows are later months of training channels; early stopping uses each arm's own loss (not comparable across arms); capacity ladder adds a researcher degree of freedom (rule fixed above); GPU/CPU availability on the laptop may force a lower step cap (would be reported).
