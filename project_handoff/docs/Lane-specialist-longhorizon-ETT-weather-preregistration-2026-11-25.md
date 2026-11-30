# Lane L: specialist corrector, long rollouts, ETT + weather – design and pre-registered readings (2026-11-25; amended before any RP/RPG number)
Why: gap check found a seasonal mean beating Panda at h336/h720 on weather and 3 of 4 ETT sets. User decision: zero-shot judged implausible; per-type specialists + routing.
Finding: Panda forecasts differ between separate processes on identical windows (series-level MAE ~0.6%); training windows ARE reproducible (hashes identical). Effects >=3% are above this noise.
Results so far (NOT part of the pre-registration; seed 0 only): RO_S_E beats Panda 0.876/0.873 and seasonal mean 0.950/0.958 (h336/h720) on ETT; RO_S_W beats Panda 0.862/0.872, ties seasonal 0.954/1.009 on weather; off-type: S_W on ETT 1.13/1.06 x Panda.

LANE: specialist corrector on ETT (E) and weather (W), LONG ROLLOUTS (768 steps = 6 chained chunks of 128), Panda-base (CPF) vs no-Panda (NP).
Written 2026-11-25 BEFORE any number.  Dev data only (ETT eval slice = suite slice; weather eval = last 20% of weather.csv, identical windows to gap_check.py).  Test split untouched.
Question: does a per-type specialist corrector (regression, L1) make Panda's long rollouts better than Panda AND than a per-series seasonal mean (the bar found in gap_check)?
Design: types E (ETTh1/h2/m1/m2, 28 channel-series) and W (weather, 21 channels).  Series-level train / stop / eval segments (no overlap).  Per-type windows use their OWN rng
  (default_rng(1000+type)), so windows do not depend on which other types are built; sha1 of every window set is logged and part of every cache name.
Arms (same 0.25M V4Net-derived net, EMA, L1, plateau stopping as suite.py): CPF  y = last + (F-last) + Delta(x, F-last)   [F = Panda forecast]
  S:E, S:W (specialists, 3 seeds), P (pooled E+W, no type id, 3 seeds); NP  y = last + G(x) + Delta(x) for S:E, S:W (seed 0; Panda-free control).
Rollouts: every arm evaluated on ALL five eval sets (own type and off-type, off-type = negative-transfer check, needed for any router).  CPF arms re-call Panda on their own corrected history each chunk.
References on the same windows: panda (chained), seasonal_mean (3 periods), seasonal_naive, ar16, hold, zero.
Metrics (per window -> series mean -> type): MAE at h96/192/336/720 in context-sd units, spread ratio, psd (log-spectral distance, steps 336-768), marginal Wasserstein, VPT.
AMENDMENT (2026-11-25, 15:55 IST, before any lane number): first-chunk (teacher-forced) training does not match long-rollout evaluation (exposure bias; my design error, inherited from the short-horizon nets).
  Added arm family RO = no-Panda net trained on K=3 CHAINED chunks (loss averaged over chunks, previous chunk's prediction detached and fed back as context), specialists S:E, S:W and pooled P, seeds 0,1,2.  RO goes FIRST in the plan.
  First-chunk CPF arms are reduced to seed 0 (control: tests whether Panda base + first-chunk training is enough).  NP first-chunk specialists seed 0 kept as the exposure-bias control.
  R8 exposure bias:    RO_S_t <= 0.97 x NP_S_t (first-chunk, own type) at h336 AND h720  -> exposure bias matters.  R1/R2/R3/R5/R6 are applied to RO arms as well (RO is the main candidate).
  Prior for R8: 55% (E), 50% (W).  Prior R1 (RO beats Panda) E 65%, W 45%; R2 (RO beats seasonal_mean) E 35%, W 30%.
AMENDMENT 2 (2026-11-25, 12:30 IST, before any RP number): the rollout-aware wins so far come from a Panda-FREE net (RO).  Added arm family RP = CPF form  y = last + (F-last) + Delta(x, F-last)  trained on
  Panda-chain-augmented contexts: for NRP train windows of length C+3H, Panda alone is rolled chunk by chunk (context_k = real context slid by Panda's own previous forecasts), and (context_k, F_k, truth_k), k=1..3, are the
  training triples.  Cost: 3 Panda calls per window, offline once per type (NRP=4000 train + 800 stop windows).  Net sees Panda-driven drift, NOT its own (a DAgger round with the net's own drift is a stated follow-up if RP < RO).
  Order: RO seed 0 (3 arms) -> RP seed 0 (3 arms) -> RO seeds 1,2 -> RP seeds 1,2 -> NP first-chunk controls.  The first-chunk CPF control is DROPPED by default (RP vs RO answers the Panda question; saves ~70 min of Panda calls); LANE_CPF=1 re-enables it.
  R9 Panda used (the corrector claim):  RP_S_t <= 0.97 x RO_S_t at h336 AND h720 on own type (series-bootstrap CI of the mean log-ratio upper bound < 0).  Prior 35% (E), 40% (W).  If R9 fails but RP ~ RO, the win is a small forecaster, not a corrector.
  R10 RP beats bars:   R1 and R2 applied to RP.  Priors: R1 E 75%, W 55%; R2 E 40%, W 35%.   R11 do-no-harm off-type: RP_S_t <= 1.03 x Panda on the OTHER type at h336 and h720 (a corrector built on Panda should not damage it off-type; RO did, S_W on ETT 1.13x).  Prior 50%.
  Validity caveats: RP trains on Panda-driven drift and is evaluated on its own drift (mismatch); 4000 train windows per type (vs 12000 for RO) - RP vs RO therefore also differs in training-set size; Panda variance between processes (~0.6% at series level).
AMENDMENT 3 (2026-11-25, 12:45 IST, before any RP number): SHAPE COMPARISON.  RP (Panda anchor, base = F-last) vs RPG (ridge anchor, F input only) vs RPS (seasonal-mean anchor, F input only); identical Panda-chain-augmented triples, net, seeds.
  RPS (seasonal anchor) is IMPLEMENTED but OFF by default (LANE_SHAPES=F,G,S enables it): its per-window period picker is poor on training windows (checked on TRAIN windows only; correct pick rate: autocorrelation-argmax ETTh1 86%, ETTm1 58%, weather 23%; best variant tried, detrended ACF, 51% / 92% / 76%).
  An RPS loss would therefore be confounded by period mis-picks.  A fair RPS test needs an oracle period per dataset (needs per-window dataset ids) or a real period classifier (part of the router work); deferred.  RPG is a forecaster-agnostic anchor; RP is not.
  R12 shape matters:   RPG (and RPS if enabled) <= 0.97 x RP at h336 AND h720 on own type (CI upper < 0)  -> Panda anchor is not the best form; RP <= 0.97 x both -> Panda anchor best.  Else: no shape difference detected.
  Priors (RP vs RPG only): RPG beats RP 40% on ETT, 40% on weather (my earlier 55%/50% was for the best of the shapes incl. the seasonal anchor).
  Caveat: RPS inherits the seasonal baseline's hand-set periods, so a RPS win is partly "known periods" knowledge, not a learned property.
PRE-STATED READINGS (type-level = mean over the type's series of series-mean MAE, seed-mean; CI = bootstrap over series of the mean log-ratio, 2000 resamples, seeds averaged first):
  R1 beats Panda:      S_t CPF <= 0.97 x Panda at h336 AND h720, upper 95% CI of mean log-ratio < 0, and better than Panda on >= 60% of the type's series.
  R2 beats seasonal:   same test against seasonal_mean (THE PRIMARY BAR: Panda is already beaten by it, so R1 without R2 means the corrector only recovers what a cheap baseline gives).
  R3 do-no-harm:       S_t CPF <= 1.03 x Panda at h96, h192, h336, h720 on own type.
  R4 Panda used:       CPF <= 0.97 x NP at h336 and h720 (own type, seed 0 comparison).
  R5 specialisation:   S_t CPF <= 0.97 x P CPF on own type at h336 and h720.
  R6 collapse flag:    an arm counts as a win only if its spread ratio is within [0.5, 2] x Panda's spread ratio on that type; otherwise "mean-collapse", not a win.
  R7 distribution:     NOT a pass criterion (regression-only arms).  Reported: psd and marginal distance vs Panda / seasonal_mean; this is what a denoising stage would have to fix.
Priors stated now: R1 E 60%, R1 W 35%, R2 E 30%, R2 W 25%, R3 E 60%, R3 W 45%, R4 E 40%, R5 35%.  Any other outcome is reported as "no support", not reinterpreted.
Caveats stated now: 3 seeds; 8 overlapping windows/series; 12k training windows per type (suite used 30k); windows within a series overlap; weather is one dataset (21 correlated channels);
  seasonal periods hand-set (24/96/144); regression-only (no denoising); one Panda; ETT eval slice is the same channels as training (later months); off-type eval uses the other type's windows.


DENOISING DECISION RULE (added 2026-11-25 16:10 IST, before any lane number; what this run can and cannot tell us about denoising)
 The run trains regression only, so it cannot show that a denoiser works.  It can show whether a distributional gap is LEFT after regression, which is the precondition for denoising.
 Reference levels come from gap_check (same windows): psd of "panda_h3_iaaft" (Panda 384 steps then IAAFT) per dataset = the distribution level a hand-off already reaches; seasonal_mean psd as second reference.
 D-GO   (denoising has a measurable job): for a type, the best arm by MAE (passes R3 do-no-harm and h336/h720 <= 1.0 x Panda) has psd >= 2.0 x the hand-off psd on that type's datasets, OR spread ratio (pred std / true std, steps 336-768) outside [0.6, 1.6].
 D-SKIP (no job for denoising on this type): best arm psd <= 1.3 x hand-off psd AND spread within [0.6, 1.6].
 D-OPEN otherwise.  A type with no arm passing do-no-harm is D-OPEN by construction (nothing to add a denoiser to).
 Also reported post hoc (no extra training): per-series G0 features (lag-1 autocorrelation, spectral flatness, ridge-explained variance) on eval contexts, to see whether any psd gap concentrates in series that pass the G0 gate (structured series) - descriptive only.
 Priors: D-GO on ETT 60%, on weather 65% (Panda psd 3.3 / 2.2 vs hand-off 0.3 / 0.9 suggests a large gap; regression-only arms are likely to keep it).  D-SKIP on either 15%.
 Not decided by this run: which denoising role (residual sampler / refiner / noise-augmented regressor), and whether any denoiser keeps the MAE win (needs the denoising run).  psd/marginal metrics rest on 8 overlapping windows per series and are noisy; treat factor-2 thresholds as coarse.

Script: lane.py (+ run_lane.bat) in panda_longhorizon_gap.
