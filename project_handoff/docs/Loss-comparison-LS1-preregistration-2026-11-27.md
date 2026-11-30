# LS1: loss-function comparison for the distribution-correcting stage. Pre-registration, written BEFORE any LS1 number
Date 2026-11-27. Dev data only; test split untouched. Seed 0, one network per arm. Follows L1 (learned statistics head + hard projection lost to the fixed rule), NC1/C1/P2 (projection gains come from copying context statistics while B/Panda phases keep timing), M1 (pointwise EDM/FM denoisers failed marginal: 0.60 and 1.16 vs 0.19 for projection).

## Question (research-first)
Global frame (user): regression stage B, then a corrector D whose job is to correct the DISTRIBUTION of B's output toward the conditional distribution of the truth, for any series type, with no per-type rule. What the loss encodes then decides what D can learn. Question: which loss family lets a learned D match or beat fixed projection (same hand-off, same eval) without per-type settings?
Competing hypotheses (none established):
H1 A proper scoring rule (energy score on patches at several scales) gives distribution + accuracy in one loss and generalises better than hand-picked statistics.
H2 A hand-picked statistics loss (sorted-value W1 + log-PSD + pointwise) is enough and easier to optimise; the energy score is too noisy in high dimension.
H3 The loss family barely matters at this data scale; data amount / B-quality shift dominates (L1 pointed this way).
H4 Any learned D collapses to "copy context statistics" = projection (no gain, no harm).
Experiment that separates them: identical architecture, data, hand-off, evaluation; only the loss differs.

## Design
Hand-off identical to P1: B chain gives steps 1-384 unchanged; D replaces the projection stage and produces steps 385-768 (tail, 384 steps) from (context 512, B tail 384). Output = B tail + residual from a zero-initialised head, so the untrained D equals B.
Network: patch transformer (16-step tokens: 32 context + 24 tail tokens, d=96, 3 layers, 4 heads, pre-norm), all inputs in context mean/sd units (per series). For stochastic arms a 16-dim Gaussian noise vector is concatenated to each tail token. Univariate (per channel) as in all previous arms; multichannel coupling NOT tested.
Training data (mixed C+E+W, one network, no type id): per type 6000 train + 1000 stop windows (512 ctx + 768 truth) from the existing lane training-series splits, with B's own 768 chain computed on each (B RP_S_C / RP_S_E / RP_S_W seed 0), eval windows exactly as L1 (T1 504 windows/42 series; ETTh1/h2/m1/m2 56 each; weather 168).
Training: AdamW 1e-3, wd 1e-4, batch 128, early stopping on the arm's OWN loss on stop windows (eval every 250 steps, patience 10, max 6000 steps).

Trained arms (all weights fixed now, no tuning on eval):
- LS_A (statistics loss, deterministic): L = mean_t w_t |y'_t - y_t| (w_t = exp(-t/96), t = tail step) + W1_marg + logPSD, where W1_marg = mean |sort(y') - sort(y)| over the tail, logPSD = mean over ~36 log-spaced bands of (log band amplitude(y') - log band amplitude(y))^2 (as in L1). Equal weights 1:1:1 (hand-set; this is the point of contrast).
- LS_E (multi-scale patch energy score, stochastic, m=4 noise draws per input): for scales w in {1,16,64,256}: sliding patches (stride max(1, w/2)), ES_w = mean_patches [ mean_j ||y'_j - y|| - 0.5 mean_{j!=k} ||y'_j - y'_k|| ] / sqrt(w); L = mean over scales (equal weights). No separate pointwise term (accuracy is the first ES term).
- LS_E1 (ablation): energy score at scale 1 only (per-step CRPS).
- LS_P (baseline): pointwise L1 only, same w_t, deterministic (expected: spread collapse like B).
References (computed in the same run): B; P1_ctx (projection, full context); P1_c256 (exploratory reference).
Not trained here: EDM/FM denoisers (M1 numbers are historical reference only, different pipeline).

Evaluation: 768 rollouts = B steps 1-384 + arm tail. Metrics via gap_check.metrics (MAE h96/192/336/720 in context-sd units, spread, psd, marg), ratios to B, geometric mean over series, series-bootstrap 95% CIs (2000), effects <3% = noise. Stochastic arms: SINGLE-DRAW metrics (distribution) and MEDIAN-OF-8 metrics (MAE protocol); single draw reported for all metrics, median for MAE. Also report sample diversity = std across 8 draws of tail / truth tail sd.
Held-out probe statistics (NOT in any loss; fixed now): P-INC = W1 between sorted first differences of the tail (pred vs truth); P-ABS = mean abs difference of autocorrelation of |x - mean(x)| at lags 1..32; P-AC = mean abs difference of autocorrelation of x at lags 1..32. Reported as ratios to B (lower better). (Note P-AC is equivalent to the spectrum, so it is in-loss for LS_A; P-INC and P-ABS are the clean probes.)

## Pre-registered readings
- LS-DIST (distribution target met, single draw / deterministic): C: marg <= 0.40 x B and |log spread| <= 0.25 (M-DIST). E, W: NC-DIST-GAIN (psd <= 0.8 x B or |log spread| smaller than B's by >= 0.15, with marg <= 1.0 x B).
- LS-MAE (accuracy kept; deterministic or median-of-8): C: mae720 <= 1.15 and mae96 <= 1.05 (M-MAE). E, W: mae at h96,192,336,720 all <= 1.03 x B (NC-MAE-OK).
- LS-VS-PROJ (vs P1_ctx in the same run, per type): TIE if no distribution metric (psd, marg, |log spread|) is worse by > 10% and no MAE worse by > 2%; BETTER if TIE and (a distribution metric improves >= 10% or a MAE improves >= 3%); WORSE otherwise.
- LS-FAMILY: LS-ENERGY-WINS if LS_E (single draw / median per protocol) meets LS-DIST and LS-MAE on >= as many types as LS_A, and is strictly more on >= 1 type or has P-INC and P-ABS ratios <= 0.9 x LS_A's on >= 2 types. LS-STAT-WINS if the mirror holds. LS-TIE otherwise.
- LS-MULTISCALE: LS_E better than LS_E1 by >= 10% on psd or on a probe in >= 2 types.
- LS-STATTERM-NEEDED: LS_A better than LS_P by >= 20% on psd or marg in >= 2 types (sanity: the statistics terms do something). LS_P expected to show spread < 0.5 on C.
- LS-GOODHART: LS_A beats LS_E on its in-loss metrics (marg, psd) but LS_E beats LS_A on both clean probes (P-INC, P-ABS) by >= 10% in >= 2 types.
- LS-MAE-COST (observation, no threshold): ratio single-draw mae720 / median-of-8 mae720 for LS_E, LS_E1 per type. Prior (math, not an experimental claim): for an independent draw from the true conditional, MSE doubles vs the conditional mean.
- LS-COLLAPSE: diversity < 0.1 for LS_E on >= 2 types (noise ignored).
- LS-PASS: some trained arm meets LS-DIST and LS-MAE on all three types and LS-VS-PROJ is TIE-or-BETTER on all three and BETTER on >= 1. LS-PARTIAL: meets LS-DIST and LS-MAE on >= 2 types. LS-NULL: no trained arm LS-VS-PROJ TIE on >= 2 types (projection stays the best).
Priors stated now: LS-PASS 15%; LS-PARTIAL 35%; LS-NULL 35%; LS-ENERGY-WINS 35%, LS-STAT-WINS 30%, TIE 35%; LS-MULTISCALE 50%; LS-STATTERM-NEEDED 75%; LS-GOODHART 25%; LS-COLLAPSE 20%; single-draw / median mae720 ratio >= 1.10 on E and W 70%.

## Decision rules for the next step (fixed now)
- LS-PASS or LS-ENERGY-WINS: leave-type-out training (hold out C, E, W in turn) plus a synthetic non-stationary family (trend, level shift, regime switch) as the generality test.
- LS-STAT-WINS: study the weights and the in-loss/probe gap before any leave-type-out.
- LS-NULL / H3 supported: report that no learned loss beat fixed projection at this data scale; next is data scale and B-quality shift (DAgger round), not another loss.

## Caveats stated now
One seed, mixed training only (no leave-type-out in LS1, so generalisation is NOT tested here); training windows have B chains produced on series B was trained on (B quality on train windows is optimistic: train-eval shift, a likely lever for D trusting B too much); ETT/weather eval windows are later months of the channels used in training; 6000 windows per type (half of L1 head's) to bound B-chain cost; univariate only; hand-set weights in LS_A (a stated contrast, not an optimum); ES at scale 256 on a 384 tail has few patches; energy score aligned to true times penalises phase errors in chaotic tails (could push samples towards the conditional mean at long horizons); probe statistics chosen by me before numbers; single-draw vs median-of-8 protocol is a choice for the user, reported both; early stopping uses each arm's own loss (not comparable across arms).
