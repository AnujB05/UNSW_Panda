# Chaotic lane: design and pre-registered readings (written 2026-11-26 BEFORE any chaotic-lane number)

## Why (research question)
On ETT/weather, Panda's forecast added nothing beyond a ridge forecast at long horizons (blend: BL/RG 0.998-0.999 ETT, 0.991 weather; see Ridge-only-and-first-chunk-controls-findings-2026-11-26). The "correct any forecaster" idea is therefore untested where Panda is strong: chaotic systems. Question: on chaotic series, does a per-type net (with or without Panda's forecast) improve Panda's LONG rollouts (768 steps = 6 chained chunks of 128), in pointwise error and/or in distribution (spread, spectrum, marginal)?

## Existing observation (gap_check rows, 42 dev chaotic systems x 3 trajectories x 4 windows; NOT part of the pre-registration)
Panda chained: MAE h96/192/336/720 = 0.342/0.470/0.558/0.659; ar16 0.616/0.685/0.726/0.763; hold 1.045/1.086/1.094/1.106; IAAFT-of-context ~1.09. Spread (std pred/std truth, steps 336-768) Panda 0.325, IAAFT 1.01; psd Panda 1.80, IAAFT 1.44, Panda 384 steps then IAAFT 1.38; marginal Wasserstein Panda 0.598, IAAFT 0.17. Hand-off (Panda 384 + IAAFT) has worse MAE at h720 (0.81 vs 0.66, ratio 1.30 [1.22,1.40] vs Panda) but spread 0.97, marg 0.165. So on chaotic data Panda is strong pointwise and collapses in spread/marginal: the gap is distributional. Earlier first-chunk pilots (Suite-CP-pilot-findings): no trained net beat Panda on T1 at h128 (best 1.05x).

## Competing hypotheses
- H1: Panda is hard to improve pointwise on chaotic systems (a 0.25M net cannot beat a 20M model trained on 2e4 chaotic ODEs); only the distribution can be improved.
- H2: A Panda-anchored net can fix Panda's drift to a flat/smooth rollout (spread 0.33) at a small MAE cost.
- H3: Any distributional gain is variance restoration that an IAAFT/bootstrap control reproduces without Panda-specific learning.
- H4: A Panda-free net (ridge + net) is competitive with Panda only at short horizons.

## Design (same machinery as lane.py; new script lane_chaos.py)
Type C: train windows from the T1 'pretrain' pool systems (52 systems), stop windows from the 'val' pool (11 systems), eval = the 42 dev systems in pool_dev (same windows as gap_check T1: 3 trajectories x 4 windows). Dev data only; test split untouched.
Arms (0.25M net, EMA, L1, plateau stopping; seeds 0,1): RO (Panda-free, K=3 chained loss), RP (Panda anchor, Panda-chain triples, NRP=2000 train + 400 stop windows; smaller than ETT's 4000 for compute), RPG (ridge anchor + F input), NP (first-chunk twin, seed 0), RG (ridge only), and a horizon-wise blend BL (ridge vs Panda, fitted per step on the RP triples).
References on the same windows: panda (chained), hold, zero, ar16, iaaft_ctx, panda_h3_iaaft (Panda 384 steps then IAAFT).
Metrics: MAE h96/192/336/720 (context-sd units), spread ratio, psd (Welch log-spectral distance, steps 336-768), marginal Wasserstein, VPT. Series-level (system-level) bootstrap CIs (2000 resamples) of mean log-ratio; effects < 3% treated as noise (Panda varies ~0.6% between processes).

## Pre-stated readings (type-level mean over the 42 systems; seed mean)
- C1 do-no-harm pointwise: arm <= 1.03 x Panda at h96,h192,h336,h720.
- C2 pointwise gain: arm <= 0.97 x Panda at h336 AND h720, CI upper < 1.
- C3 distribution gain: arm psd <= 0.8 x Panda psd AND marginal <= 0.8 x Panda marginal, with spread within [0.6, 1.6] (the collapse flag: a spread outside this range does not count as a win), AND C1 holds.
- C4 Panda used: RP <= 0.97 x RO at h336 and h720 (or RO fails C1 while RP passes it).
- C5 Panda adds beyond ridge (blend): BL <= 0.97 x RG at h336 and h720.
- C6 control for C3: any distributional gain must also exceed the Panda-384+IAAFT hand-off in MAE at h720 (hand-off is the cheap bar: MAE ratio 1.30 vs Panda).
Priors stated now: C1 for RP 50%, for RO 5%, for RPG 25%; C2 for any arm 10%; C3 for any arm 15%; C4 75%; C5 90%. Expectation: RO loses to Panda at every horizon (85%); hand-off bar is hard to beat in distribution but loses in MAE.
Any other outcome is reported as no support, not reinterpreted.

## Caveats stated now
- 3 trajectories x 4 windows per system; windows overlap; one Panda checkpoint (Panda varies ~0.6% across processes).
- Training systems differ from eval systems (held-out systems): this tests generalisation across systems, not per-system specialisation (the user's preferred per-system specialists are NOT tested here; the zero-shot-across-systems framing is). A per-system specialist test needs a later lane.
- RP triples use 2000 windows (vs 4000 on ETT/weather): RP vs RO is confounded by data size; the ETT equal-window control showed ~2% effect.
- IAAFT hand-off is a single draw per window; distribution metrics (psd, marg) are noisy at 12 windows per system.
