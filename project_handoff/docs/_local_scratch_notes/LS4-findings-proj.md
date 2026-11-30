# LS4 findings (2026-11-28): does projection generalise, and does D6p transfer across types? One seed, dev data, CPU scale
Pre-registration: LS4-preregistration-2026-11-28. Both parts finished (ls4a 413 s; ls4b 5713 s on the laptop).

## LS4a: projection on 10 new datasets, base = Panda alone (no training)
Ratios of P1_ctx to Panda (geometric mean over series; lower is better; spread = P1 pred std / true std, with Panda's in the last column):
| dataset | n series | mae720 | psd | marg | spread (Panda) | rule verdict |
|---|---|---|---|---|---|---|
| exchange_rate | 8 | 1.045 | 0.226 | 1.019 | 1.63 (0.45) | WORKS |
| solar_AL | 16 | 1.011 | 0.373 | 0.443 | 1.16 (0.55) | WORKS |
| electricity | 16 | 1.092 | 0.127 | 0.508 | 1.13 (0.43) | TRADEOFF |
| traffic | 16 | 1.149 | 0.109 | 0.247 | 0.99 (0.26) | TRADEOFF |
| RW | 20 | 1.063 | 0.161 | 1.007 | 1.39 (0.22) | TRADEOFF |
| TREND | 20 | 1.400 | 0.122 | 1.520 | 1.15 (0.61) | TRADEOFF (literal) |
| REGIME | 20 | 1.083 | 0.074 | 0.668 | 1.01 (0.12) | TRADEOFF |
| CHPER | 20 | 1.110 | 0.136 | 0.147 | 0.98 (0.57) | TRADEOFF |
| STATSEAS | 20 | 1.213 | 0.068 | 0.150 | 0.95 (0.12) | TRADEOFF |
| SPIKY | 20 | 1.114 | 0.150 | 0.645 | 1.76 (0.28) | TRADEOFF |
H3_IAAFT (random-phase surrogate from step 385) reaches nearly the same psd and marg as P1_ctx on every dataset but has higher mae720 on most (electricity 1.223, CHPER 1.253, solar 1.108, traffic 1.247 vs 1.092/1.110/1.011/1.149). P1_c256 is close to P1_ctx and beat it only on RW.
Readings (as pre-registered, literal): PROJ-GENERAL true (prior 35%); PROJ-NONSTAT-FAIL false (prior 65%); PROJ-C256 false (prior 55%). Caveat on the rule: DIST-GAIN used "psd or marg", so a psd gain alone qualifies, and Panda's tails are low-variance (spread 0.12-0.61), so variance-restoring methods win psd trivially. TREND has marg 1.52 and mae720 1.40; if marginal harm overrides, TREND is HARMS (post-hoc reading); NONSTAT-FAIL is still false (1 of 3). On marg alone: gain on solar, electricity, traffic, REGIME, CHPER, STATSEAS, SPIKY (7/10); none on exchange and RW; harm on TREND.

## LS4b: leave-type-out D6p (ratios to B at h720; single draw = median, deterministic)
| held-out | model | mae720 | psd | marg | spread | p_inc | p_abs |
|---|---|---|---|---|---|---|---|
| C | P1_ctx | 1.130 | 0.604 | 0.191 | 0.98 | 0.48 | 0.45 |
| C | D6p in-type (LS3) | 1.103 | 0.603 | 0.308 | 0.88 | 0.47 | 0.46 |
| C | D6p_outC (E+W) | 1.099 | 0.622 | 0.390 | 0.84 | 0.48 | 0.46 |
| E | P1_ctx | 1.043 | 0.268 | 0.800 | 1.12 | 0.52 | 0.66 |
| E | D6p in-type | 1.025 | 0.264 | 0.800 | 0.97 | 0.50 | 0.65 |
| E | D6p_outE (C+W) | 1.031 | 0.265 | 0.802 | 1.00 | 0.51 | 0.66 |
| W | P1_ctx | 1.027 | 0.897 | 0.840 | 1.42 | 1.14 | 0.69 |
| W | D6p in-type | 1.056 | 0.860 | 0.939 | 1.09 | 1.13 | 0.74 |
| W | D6p_outW (C+E) | 1.026 | 0.855 | 0.931 | 0.95 | 1.08 | 0.75 |
Best steps: outC 3500, outE 3250, outW 2500.
Readings vs P1_ctx (WORSE if psd or marg > 1.10x, spread worse by > 10%, or MAE > 1.02x): C WORSE (marg 2.04x, spread), E TIE, W WORSE (marg 1.108x, borderline). LS4b-ROBUST false (1 of 3, prior 50%); LS4b-HARM-OOD true by the rule (2 of 3; prior 30%); LS4b-GAIN false. LS4b-TYPE-SPECIFIC true only on C (marg to projection 2.04x out vs 1.61x in-type); E same; on W the held-out model is slightly better than in-type.

## Inference (separated from observation)
1. A learned stage trained on other types behaves almost as it does on its own type (E identical; W equal or better; C marginal 0.39 vs 0.31). The HARM-OOD verdict is not a transfer failure: in-type D6p was already WORSE than projection on C and W in LS3. Both are small costs relative to projection, not new damage from distribution shift. Confidence: medium (three folds, one seed).
2. The learned stage adds nothing over projection on any type, in-type or held-out. This is consistent with LS3 but still does not show a larger or better-trained stage cannot.
3. Projection generalises as a distribution corrector to 7 of 10 new datasets on the marginal and to all 10 on the spectrum, with an MAE cost of +1% to +40% (median about +10%). Its failure case so far is unbounded level drift (TREND, and no marginal gain on RW and exchange). Level-drift hypothesis, based on my synthetic families, confidence medium-low. Alternatives: the failure is a metric artefact (marginal of a wandering path); a trend-aware variant of projection would fix it; Panda already carries the drift and projection clips it.
4. The advantage of projection over a plain surrogate hand-off is MAE (keeping Panda's phases), not distribution. Confidence: medium-high; repeats across 10 datasets.
5. The MAE cost is real and largest where Panda still has long-horizon skill (STATSEAS +21%, TREND +40%, traffic +15%). A two-readout design (distribution from projection, MAE from an unprojected path) is the untested next step.

## Caveats
One seed. Panda is the base for LS4a (B is type-specific), so LS4a does not test the full pipeline. Synthetic families are hand-built and few. Real channels within a dataset are correlated, so effective n is below the series count. LS4b folds train on CPU-scale models; E/W eval windows are not clean held-out (LS2 A2). The rule's "or" in DIST-GAIN is lenient; the stricter reading above is post-hoc. No CI-based claim is made for differences under 3%.

## Next options (not started)
(i) Two-readout end-to-end test: distribution output from projection, MAE output from the unprojected path (or a median readout), on all 13 datasets. (ii) A gate or trend-aware variant for level-drifting series, with a pre-registered detector. (iii) Repeat LS4a with Chronos as the base. (iv) Series-held-out cross-fit only if a learned stage ever beats projection.
