# LS5 findings: interpolating between point tail and projected tail (2026-11-28)
Pre-registration: LS5-preregistration-2026-11-28. One seed, dev data, CPU scale. Ratios to BASE (unprojected tail), geometric mean over series. c = mae720 ratio - 1; Q = sqrt(psd*marg); g = (1-Q_m)/(1-Q_PROJ). C/E/W eval windows are not clean held-out. Only mae720 and distribution metrics can move (hand-off at 384).

## Observations
Part 1, BLEND_a = (1-a)*BASE + a*PROJ, 13 sets (mae720 / psd / marg / Q):
| set | a=0.25 | a=0.5 | a=1 |
|---|---|---|---|
| C | 1.004/0.75/0.83/0.79 | 1.028/0.62/0.62/0.62 | 1.130/0.60/0.19/0.34 |
| E | 0.989/0.59/0.93/0.74 | 0.993/0.36/0.87/0.56 | 1.043/0.27/0.80/0.46 |
| W | 0.992/0.79/0.94/0.87 | 0.993/0.75/0.89/0.81 | 1.027/0.90/0.84/0.87 |
| traffic | 1.006/0.37/0.82/0.55 | 1.036/0.19/0.60/0.34 | 1.149/0.11/0.25/0.16 |
| TREND | 1.069/0.44/1.10/0.69 | 1.167/0.24/1.22/0.54 | 1.400/0.12/1.52/0.43 |
| exchange | 1.008/0.33/1.00/0.57 | 1.018/0.19/1.00/0.44 | 1.045/0.23/1.02/0.48 |
Part 2, TAU (D5 draw0 noise level around the median, K=16): single draw (tau=1) costs mae720 +0.12 (W), +0.14 (E), +0.33 (C). TAU_0 reproduces LS2 D5 median (E 0.981, W 0.970, C 1.057): pipeline check passed. SANITY (BLEND_0 = 1) passed.
Part 3, LAM (lambda-conditioned learned corrector on projected tail, trained on mixed C/E/W; best step 1250, early stop 3250; stop loss 0.756 of B-tail loss), mae720 / Q:
| type | LAM_0 | LAM_0.1 | LAM_1.0 |
|---|---|---|---|
| C | 1.056/0.855 | 1.061/0.849 | 1.103/0.803 |
| E | 1.009/0.682 | 1.012/0.676 | 1.040/0.661 |
| W | 0.996/0.876 | 0.998/0.874 | 1.019/0.879 |
Info check: LAM_0 mae720 expected <=1.02; met on E, W, violated on C (1.056).

## Pre-registered readings
- LS5-FRONTIER: TRUE (9/13 at a=0.25, 8/13 at 0.5, 4/13 at 0.75; prior 40%).
- LS5-CONVEX: TRUE (median margin +0.56, n=11; prior 45%).
- LS5-TAU: FALSE on C, E, W (prior 15%).
- LS5-TREND: TRUE for TREND (no interior alpha with Q<1 and c<=0.03); exchange_rate and RW do have one (gain is spectral).
- LS5-LEARNED: FALSE (no lambda beats the blend curve by >=0.03 Q at equal cost on >=2 types). LS5-LEARNED-DOMINATED: TRUE (every lambda is worse than the blend curve by >0.03 on >=2 types: C worse by 0.33-0.40, E by 0.09-0.21; W slightly better, -0.02 to -0.06, except lambda=1).

## Inference (separated)
1. A fixed blend with a around 0.25-0.5 retains most of the spectral gain at about zero MAE cost on most sets. Alternatives: (a) the gain is just variance restoration rather than better dynamics; (b) it is an artefact of psd being very sensitive to small amplitude changes; (c) the rule's c<=0.03 threshold is lenient. Confidence: medium-high that the shape holds on these 13 sets; low that it transfers to other bases.
2. The cheap part is spectrum; marginal gain is roughly proportional to a (keeps 21-35% at a=0.25). Q mixes both, so FRONTIER overstates the distribution gain. Confidence: medium-high (direct from the psd/marg columns).
3. The learned stage does not improve on a linear blend. Alternatives: (a) 0.69M model/4000-step budget too small; (b) training pool was B's first 2000 windows per type, mixed types with one lambda embedding; (c) the loss (unweighted L1 + lambda*(W1 + log-PSD)) is not well-matched to the Q metric; (d) projection is a strong exact prior that a learner struggles to reproduce (consistent with LS2-LS4). Not distinguished by this experiment. Confidence: medium that a learned stage at this scale is not worth it; low on why.
4. Noise injection (TAU) as the distribution knob is worse than blending: it spends MAE on variance without fixing marg/level. Confidence: medium.

## Caveats
One seed; C/E/W LAM/TAU only; one trend-type failure (TREND) means a blend is not safe on level-drifting series without a gate; no clean held-out for C/E/W windows; Q is our own composite; bootstrap CIs not tabulated here; effects <3% are noise.

## What this says
A parameter-free blend between base and projected tails is a competitive interpolator, and the learned lambda stage adds nothing over it here. It does not show that no learned interpolator could beat it.
