# Ridge-only control and first-chunk (NP) control: findings (2026-11-26)

Scripts: lane.py (RO/RP/RPG/NP arms, all seeds done; "lane DONE" 2026-11-25 19:27 UTC), lane_ridge.py + run_ridge.bat (ridge-only RG arms, run 2026-11-26 05:15 Sydney, deterministic, no net, no Panda). Same eval windows and chaining as RO. Dev data only. Series-level bootstrap CIs (2000 resamples) of the mean log-ratio; MAE at h336/h720.

## Observation 1: first-chunk control (NP, seed 0) vs rollout net (RO, 3 seeds)
Pre-registered R8: RO <= 0.97 x NP at h336 AND h720 -> exposure bias matters. NOT met.
- ETT: RO/NP 0.993 [0.982,1.005] (h336), 0.988 [0.975,1.000] (h720)
- Weather: RO/NP 1.012 [0.989,1.037], 1.008 [0.984,1.030]
- NP/Panda: ETT 0.883/0.886, weather 0.850/0.860 (about the same gain as RO). Spread and psd also the same (ETT spread 0.41 vs 0.42).
- NP form is the same as RO (y = last + G(x) + Delta(x); 248,176 params). Caveat: NP is seed 0 only.

## Observation 2: ridge-only (RG: y = last + g(x), no net)
- ETT: RG/Panda 0.887 [0.855,0.922] / 0.894 [0.859,0.931]; RO/Panda 0.877 / 0.875. RO/RG 0.988 [0.978,0.997] / 0.978 [0.961,0.993]. The ridge anchor alone gives about 90% of the ETT gain; the net adds about 1-2%.
- ETT: RG vs seasonal mean 0.963 [0.932,0.997] / 0.981 [0.956,1.008].
- Weather: RG/Panda 0.948 [0.906,0.995] / 0.988 [0.932,1.066] (about Panda). RO/RG 0.908 [0.859,0.952] / 0.878 [0.812,0.938]; NP/RG 0.897 / 0.870. The net adds about 10-12% on weather, and first-chunk training is enough.
- Pooled vs specialist ridge: ETT 1.037 / 1.020; weather 0.982 / 0.951 (pooled ridge is better on weather).
- Spread: RG 0.40 (ETT) / 0.61 (W); RO 0.41 / 0.63. psd: RG 2.26 / 2.09; RO 2.14 / 1.72.

## Observation 3: horizon-wise blend of Panda's forecast F with the ridge forecast g (lane_blend.py, run 2026-11-26 ~13:10 Sydney)
Rule written before the run: Panda adds information if BL <= 0.97 x RG at h336 AND h720 (CI upper < 1). Form: y = last + (1-w_h) g + w_h (F-last), w_h per horizon step in [0,1], least squares on cached Panda-chain triples (4000 windows x 3 chunks), smoothed 9 steps; rolled out with Panda re-called on blended history. BLa = fit on chunks 1-3 (Panda-drift contexts); BLb = fit on chunk 1 only (clean contexts).
- ETT: BL/RG 1.000 [1.000,1.000] / 1.000 (BLa); 0.998 [0.996,1.000] / 0.999 [0.997,1.000] (BLb). Fitted w: BLa ~0.00 everywhere; BLb 0.26 at the first 16 steps falling to ~0.02 after step 48.
- Weather: BL/RG 0.991 [0.987,0.995] at h336 and 0.991 [0.987,0.994] at h720 (both variants). Fitted w: BLa 0.14 -> 0.04; BLb 0.44 at the first 16 steps -> 0.03.
- Rule NOT met (the best improvement is 1% on weather, 0.2% on ETT). BL vs the full rollout net: ETT 1.01-1.02 (worse), weather 1.09-1.13 (worse).
- Reading: Panda's forecast carries some short-horizon information (weights 0.26-0.44 in the first chunk steps) but almost nothing that survives to h336/h720. Per-step weights are fit on the training windows only; one Panda; no net involved.
- Confidence: high that, on ETT and weather, Panda's forecast is nearly redundant with a ridge forecast at long horizons; medium that a learned (not linear) combination could not extract more (the Panda-anchored/ridge-anchored nets did not).

## Inference (not directly tested)
- The gain over Panda is NOT due to rollout training and NOT due to Panda's forecast. On ETT it is mostly an in-domain ridge forecaster beating zero-shot Panda; on weather the learned net matters, but trained on first chunks.
- Alternative explanations still open: (a) the net on weather learns structure the ridge lacks (seasonality/cross-time) - not isolated from just "more capacity"; (b) ridge fit on in-domain windows leaks period/level information a zero-shot model lacks; (c) the ETT eval slice shares channels with training (later months), so in-domain advantage may be inflated; (d) NP is seed 0 only.
- Confidence: high that rollout training adds nothing here (CIs tight, three arms agree); medium that the ETT net adds only 1-2% (small, CI barely excludes 1); low on why the net helps on weather.

## Implications for the report
Claims "rollout-trained", "gain attributable to rollout training", "net trained for rollouts" are unsupported. Reframe: type-specific in-domain correction; ridge anchor explains most of ETT; net needed on weather; rollout objective tested and not needed; Panda's forecast tested as input, as anchor and as a horizon-wise blend component and adds nothing detectable at long horizons.
