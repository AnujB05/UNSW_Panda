# LS7a findings (2026-11-28)

Run: dn_ls7a.py, 1013 s, 63 arms x 9 sets, one seed, dev data only. Output ls7a_rows.csv; analysis ls7a_analyze.py (SANITY BLEND_0 ratios == 1: true). Readings below are the pre-registered ones (LS7a prereg + A1). Operators selected on stop pools (per type, cost cap on c = mae720 ratio - 1, plus P-INC/P-AC <= 1.10), tested on eval sets.

## Observations (test = eval sets, ratios to BASE, geometric mean)
| type, cap | selected | stop c / Q | test c / Q |
|---|---|---|---|
| C 0.05 | BLEND_0.5 | +0.048 / 0.595 | +0.028 / 0.619 |
| C 0.10 | BLEND_0.7 | +0.090 / 0.478 | +0.060 / 0.502 |
| C 0.15 | BLEND_0.9 | +0.142 / 0.372 | +0.104 / 0.392 |
| E 0.01 | BAND_0_0_0.5 (best plain blend 0.4) | +0.008 / 0.586 | +0.007 / 0.600 (blend: -0.010 / 0.621) |
| W 0.01 | BLEND_0.6 | +0.009 / 0.731 | -0.003 / 0.810 |
Controls: BLEND_1.0 test c/Q: C +0.130/0.339, E +0.043/0.463, W +0.027/0.868. Pooled single blend CWE* = BLEND_0.4.

## Pre-registered readings
- B7-TRANSFER: TRUE for all 5 (type, cap) cells (stop-selected arm still improves Q on eval).
- B7-C-GAIN (C cap 0.10 test Q <= 0.50): FALSE, Q = 0.502 (misses by 0.002; within noise of the threshold, but the rule is the rule).
- B7-EW-GAIN: E (<= 0.65) TRUE; W (<= 0.80) FALSE (0.810).
- B7-BEATS-BLEND: FALSE in all 5 cells. In every cell the selected arm is a plain blend, except E where a BAND arm is picked on stop but is not better than the blend on test in a way that counts.
- B7-TYPE-DIFF: E TRUE, W FALSE.
- B7-ONE-BRIDGE (pooled blend within 0.03 test Q of each type-specific arm): C FALSE, E TRUE, W TRUE -> FALSE overall.
- B7-SHRINK (|stop Q - test Q| <= 0.05): W 0.08 fails -> FALSE. W stop Q 0.731 vs test 0.810.

## Interpretation (separated)
Observed: with a finer alpha grid and stop-pool selection, no richer operator (BAND, HRAMP, QM, RESIDW) beats the plain blend on held-out eval sets under the registered rule. The selected blend strength rises with the permitted MAE cost for C (0.5 -> 0.7 -> 0.9), i.e. a cost-vs-distribution frontier, not a free gain.
Inferred: the useful per-type knob is the blend strength (and the cost budget), not the operator family. C needs strong blending and pays ~3-10% MAE; E and W reach near-zero cost at alpha 0.4-0.6.
Speculative: richer, learned bridges (Schrodinger bridge / flow matching) would have to beat this frontier; the cheap-operator null makes that prior low (~15% as stated earlier), not established.

Alternative explanations for "no operator beats the blend": (1) the blend is near the Pareto frontier for this base+projection pair, so nothing cheap can improve; (2) operator parameter grids were too coarse or mis-targeted for the true structure (e.g. band edges); (3) stop pools are not representative enough of eval sets for selection among many arms to transfer (W shrink 0.08 supports this for W). Confidence that (1) holds for C: medium; for E/W: low-medium (E showed a BAND arm at c +0.007 vs blend -0.010, so the cost side is noisy).

Reviewer notes: one seed; <3% effects treated as noise (so E, W cost differences of ~0.01 are noise); E/W eval sets were not clean held-out in earlier docs (LS2 A2); W had 1 exact context overlap in 1894 stop windows (negligible); composite Q = sqrt(psd*marg) hides psd/marg trade (E: psd 0.37 but marg 0.97 for the BAND arm; the gain is almost entirely spectral); only Panda as base.
What would falsify "blend is enough": an arm that, on held-out eval, lies below the blend frontier by > 0.03 Q at equal c across >= 2 types; none found here.

## Consequences
1. Per-type recipe = {blend strength alpha, selected by cost cap on the stop pool}; type-specific alphas are needed for C vs E/W (ONE-BRIDGE false, driven by C).
2. Pooled alpha 0.4 is acceptable for E and W (within 0.03 of their specific arms) but not for C.
3. Do not spend compute on more cheap operators. Remaining open questions: type labels (router), Chronos replication, multi-seed, and whether a learned bridge crosses the frontier.
