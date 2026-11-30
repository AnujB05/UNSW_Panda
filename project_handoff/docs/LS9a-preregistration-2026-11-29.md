# LS9a pre-registration: untouched chaotic test systems (item 2, stage 1) (2026-11-29; written before any LS9a number)
## Question
Do the chaotic-series results (reshape-and-mix, LS7a) hold on systems never used for selection, training or stopping in this pipeline? This is the clean test that the E/W eval sets (reused) cannot give.
## Data (frozen now)
29 systems with split == 'test' in c9data/pool/pool_selection.json (ACTAttractor ... YuWang2). Windows exactly as the dev eval: 3 trajectories per system evenly spaced, 4 windows per trajectory (evenly spaced starts), context 512, future 768, per-window standardisation (suite.eval_windows, rng 7), channel 0. Expected 348 windows.
## Pipeline (frozen, identical to LS7a dev run; nothing re-fit)
- R: net RP_S_C seed 0 (Panda-anchored, the net used on the dev eval), chained 6 chunks of 128, Panda forecasts recomputed in the cloud (same weights; chunk-1 MAE vs truth on the dev eval: 0.3913 stored vs 0.3914 here, per-window correlation 0.998; individual forecasts are not bit-identical).
- P: context projection ('000a' as in LS5-LS8). Blend (1-a)R + aP on steps 385-768.
- Frozen weights from the dev stop pool (LS7a): a = 0.5 (cap 0.05), 0.7 (cap 0.10, MAIN), 0.9 (cap 0.15). No re-selection on the test systems. Full a grid reported descriptively.
- Metrics: ratios to BASE (R), geometric mean over windows' series values; c = mae720 ratio - 1; Q = sqrt(psd ratio * marg ratio); probes P-INC, P-AC. Panda-only chain also scored (MAE ratios of R and blend to Panda at 336/720). Bootstrap over systems (29) for CIs.
## Readings (all on the untouched systems, selection fixed first)
- U1 TRANSFER (as B7-TRANSFER): at each frozen a, test c <= cap + 0.01 and P-INC, P-AC ratios <= 1.10. Prior 70%.
- U2 GAIN REPRODUCES: at a = 0.7, Q <= 0.60 and |Q - 0.502| <= 0.05 (0.502 = dev eval). Prior 60%.
- U3 R SANITY: R/Panda MAE ratio at 336 and 720 within 0.03 of the dev eval values (to be read from the dev eval Pb vs stored Panda chain, computed before looking at test numbers), so that a change in base behaviour is detected. Prior 70%.
- U4 FRONTIER ORDER: Q decreases and c increases monotonically in a across the grid (descriptive consistency check).
## Interpretation rules (written now)
U1 and U2 true: chaotic reshape-and-mix claim survives an untouched test (still one seed, 29 systems, Panda base; not a claim for ETT/weather). U2 false with U1 true: realism gain smaller than on dev -> dev reading optimistic; report the size. U1 false: cost transfer fails. U3 false: the cloud Panda or the system set differs in difficulty, so U1/U2 are not comparable; report separately.
## Caveats stated now
Untouched by our pipeline, but Panda's own pretraining set may contain dysts systems overlapping these (no contamination check done); one seed; 29 systems; Panda numerics differ slightly from the laptop run; stage 2 (new real datasets as a transfer test of the ETT/weather nets) is a separate pre-registration; the missing combination (reshaping the plain rollout net on E/W) is separate too.
## Addendum (written before any LS9a test number)
U3 dev reference values, computed from the dev eval (stored Pb vs stored Panda chain, 504 windows): R/Panda series-level geometric-mean MAE ratio = 1.0145 at h336, 1.0020 at h720 (mean-of-means ratio 0.9966, 0.9921). U3 passes if test values are within 0.03 of these on the same series-level definition.
