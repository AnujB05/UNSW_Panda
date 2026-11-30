# LS10 findings: is reshape-and-mix a base-agnostic corrector? (2026-11-29)
Pre-registration: claude/LS10-preregistration-2026-11-29 (no amendments). Code ls9/ls10_run.py, ls10_analyze.py; output ls10/out/ls10_analysis.txt. Fixed strength a = 0.4 for all cells. Bases run: B1 Panda, B2 seasonal mean, B3 chained ridge, B4 rollout net (seeds 0-2; chaotic: Panda-anchored net s0). **B5 Chronos was NOT run** (secondary; staged and installed but not executed; the claim below is for B1-B4 only). Real-data cells: 5 groups x 4 bases = 20; chaotic: 2 cells. Windows reused from LS9; nothing tuned in LS10. One Panda (stored chains), deterministic bases have no seed variation.

## Observations (OURS at a=0.4; ratios to the cell's own base)
- Realism: Q 0.43-0.62 in 19 of 20 real-data cells; the exception is solar x seasonal mean (0.85). Chaotic: Q 0.625 (Panda), 0.669 (net). Exchange rate (descriptive): Q 0.47-0.52 at c within +-0.017.
- Cost (c = MAE ratio - 1): -0.108 to +0.059. Cells above +0.02: seasonal mean on electricity (+0.059), traffic (+0.049), solar (+0.024); ETT x Panda and ETT x rollout net seed 0 at +0.0201 (one hundredth of a point over the cap). Cells below zero include solar (ridge -0.108, rollout net -0.062), traffic x rollout net -0.031, weather x ridge -0.028. Chaotic: +0.033 (Panda), +0.030 (net).
- Downstream (OURS/base, median over bases per group): peak error 0.63-0.77, ramp error 0.60-0.69 (all five groups well under 0.90); exceedance-rate error 0.88-0.97 (only traffic <= 0.90); top-decile timing F1 median ratio 0.91 (worse: weather 1.03, traffic 0.98, others 0.87-0.93).
- Seeds (rollout net, E/W groups): Q identical to 0.01 across seeds in every group; c varies by <= 0.015 (ETT +0.019 / +0.020 / +0.021).
- Cheap competitors (mean over real cells at a=0.4, c / Q): OURS -0.001 / 0.54; C1 std-rescale +0.006 / 0.84; C2 marginal-only -0.016 / 0.67; C3 spectral-only +0.013 / 0.59; C4 noise +0.052 / 0.73. PSD ratio: OURS 0.36 vs C2 0.56; marginal ratio: OURS 0.84 vs C2 0.81 (equal).

## Pre-registered readings
- K1 REALISM (Q <= 0.80 in >= 90% of cells): TRUE (19/20).
- K2 COST (c <= 0.02 in >= 90% of cells, none > 0.05; chaotic <= 0.05): FALSE (15/20 cells; max +0.059; chaotic cap met). The misses are the seasonal-mean base on three groups plus two ETT cells missing by 0.0001.
- K3 BEATS CHEAP FIXES (matched-cost Q lower by >= 0.03 in >= 60% of cells, per competitor): TRUE for all four (C1 20/20, C2 13/20, C3 16/20, C4 17/20). Weakest margin is C2 (marginal-only): C2 is better or tied on 7 cells, mostly traffic and solar.
- K4 DOWNSTREAM: FALSE. Peak and ramp errors improve strongly; exceedance-rate improves only slightly (<= 0.90 in 1 of 5 groups); timing F1 gets worse (median 0.91).
- K5 SEEDS: FALSE as registered (ETT seeds 0 and 1 exceed c = 0.02 by 0.0001-0.0009); TRUE in the other four groups.
- Decision rule: K2 and K4 false -> not "claim supported". Reported as observed: realism gain is base-agnostic and beats cheap alternatives, the cost cap holds for Panda, ridge and the trained net (ETT at the cap), but fails for the seasonal-mean base; event-level gains are in peaks and ramps, not in exceedance rates or timing.

## Interpretation
- Observed: on four different bases, the mix gives Q about 0.5 at roughly zero MAE cost on real data, and chaotic costs ~3%.
- Likely, not isolated: the seasonal mean is the base that pays MAE because it is already near-optimal on strongly periodic series (it beats Panda and the nets there in LS9c), so reshaping it removes accuracy. Alternative: the reference statistics (context) are less valid for the near-deterministic series. Medium confidence.
- C2 (rank-remap only) gives the same marginal improvement as OURS (0.81 vs 0.84), slightly better MAE, and wins on traffic and solar. OURS's advantage is in PSD (0.36 vs 0.56): the spectral step carries it. Alternative explanations: (1) PSD is the main thing OURS buys, at a small cost; (2) for periodic series C2 already restores structure because the base's phases are right; (3) Q (a geometric mean of PSD and marginal) rewards PSD because PSD ratios fall further. Not separated.
- Peak/ramp gains vs exceedance/timing: the operator widens amplitude and speeds up ramps but does not know when events happen; consistent with the ChatGPT review's warning, not a direct test of it.
- K2 and K5 failures at ETT are 0.0001-0.0009 over the cap; they are real under the pre-registered rule and should not be rounded away, but the margin is within noise for one seed.
## Not done / next
Chronos base (B5). A task-level downstream test (e.g. storage or reserve decision). A per-base choice of a (here fixed 0.4). Learned-corrector competitor (amendment). For the paper: the claim that survives is "base-agnostic realism gain, cheap, beats variance-rescale/noise, but a marginal-only remap is a strong simple alternative on periodic series; event-level gains are in peak and ramp magnitude, not timing".
