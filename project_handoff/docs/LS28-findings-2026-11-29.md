# LS28 findings (2026-11-29)

Pre-registered battery (6 tasks, primary = electricity/traffic/solar, dev = ETTh1/ETTh2/weather). B1 NO-HARM met for V1 (worst primary task reserve -1.5% vs base, dev -3.2%); B2 met (Q 0.64 vs 0.63). B3 VALUE BEYOND RESCALING not met by the rule (needs >=2 tasks incl. a shape task): only T5 ramp reserve beats both variance-matched and max-matched (+33.4% / +23.0%, CIs exclude 0; dev +33.4% / +31.3%). T1 peak, T4 duration, T6 fluctuation: ties or loses to max-matched rescale (M uses the projection's own max: a harsh control). T2 reserve: -1.5% vs base, -6.0% vs variance-matched. T3 storage: V1 +9.4% vs base (V0 -5.9%). V1 adopted under the LS28 rule as the level-preserving realism stage (post-hoc candidate promoted by the battery rule); not confirmatory (dev-reused windows). Ramp-size is a spectral-shape statistic: hypothesis that spectral matching, not scale, explains T5 (medium-low confidence, not isolated).

```

== PRIMARY: relative cost reduction (positive = better); [95% CI] ; V1 vs A, D, M and V0 vs A
T1 peak capacity          V1 vs A +0.358 [+0.340,+0.377] | vs D +0.298 [+0.279,+0.317] | vs M +0.006 [-0.006,+0.020] || V0 vs A +0.359 [+0.340,+0.377]
T2 reserve r=.5           V1 vs A -0.015 [-0.025,-0.006] | vs D -0.060 [-0.069,-0.051] | vs M +0.011 [-0.037,+0.052] || V0 vs A -0.017 [-0.031,-0.004]
T3 storage range          V1 vs A +0.094 [+0.078,+0.115] | vs D +0.068 [+0.056,+0.086] | vs M -0.008 [-0.023,+0.002] || V0 vs A -0.059 [-0.084,-0.025]
T4 overload duration      V1 vs A +0.365 [+0.326,+0.404] | vs D +0.344 [+0.303,+0.386] | vs M -0.015 [-0.085,+0.053] || V0 vs A +0.357 [+0.319,+0.397]
T5 ramp reserve           V1 vs A +0.361 [+0.350,+0.372] | vs D +0.334 [+0.322,+0.346] | vs M +0.230 [+0.215,+0.246] || V0 vs A +0.361 [+0.350,+0.372]
T6 level-free fluctuation V1 vs A +0.368 [+0.352,+0.382] | vs D +0.280 [+0.263,+0.296] | vs M -0.338 [-0.402,-0.281] || V0 vs A +0.368 [+0.352,+0.383]

== DEV: relative cost reduction (positive = better); [95% CI] ; V1 vs A, D, M and V0 vs A
T1 peak capacity          V1 vs A +0.282 [+0.247,+0.322] | vs D +0.170 [+0.131,+0.208] | vs M +0.014 [-0.007,+0.031] || V0 vs A +0.286 [+0.249,+0.330]
T2 reserve r=.5           V1 vs A -0.032 [-0.045,-0.022] | vs D -0.020 [-0.032,-0.010] | vs M +0.045 [+0.018,+0.072] || V0 vs A -0.023 [-0.037,-0.008]
T3 storage range          V1 vs A +0.031 [+0.025,+0.043] | vs D +0.022 [+0.016,+0.032] | vs M +0.009 [+0.002,+0.018] || V0 vs A -0.118 [-0.150,-0.090]
T4 overload duration      V1 vs A +0.120 [+0.037,+0.197] | vs D +0.089 [+0.048,+0.162] | vs M -0.010 [-0.145,+0.061] || V0 vs A +0.101 [+0.070,+0.164]
T5 ramp reserve           V1 vs A +0.364 [+0.341,+0.393] | vs D +0.334 [+0.312,+0.362] | vs M +0.313 [+0.288,+0.341] || V0 vs A +0.364 [+0.341,+0.392]
T6 level-free fluctuation V1 vs A +0.343 [+0.319,+0.370] | vs D +0.220 [+0.202,+0.244] | vs M +0.042 [-0.014,+0.078] || V0 vs A +0.343 [+0.319,+0.369]

B1 NO-HARM (V1): True | primary V1 vs A: {'T1': np.float64(0.358), 'T2': np.float64(-0.015), 'T3': np.float64(0.094), 'T4': np.float64(0.365), 'T5': np.float64(0.361), 'T6': np.float64(0.368)} | dev V1 vs A: {'T1': np.float64(0.282), 'T2': np.float64(-0.032), 'T3': np.float64(0.031), 'T4': np.float64(0.12), 'T5': np.float64(0.364), 'T6': np.float64(0.343)}
B3 tasks where V1 beats D and M by >=5% (CI>0): ['T5'] shape tasks among them: ['T5'] => VALUE BEYOND RESCALING: False

sensitivity T2 (primary), V1 vs A and vs D
cu  2 r 0.0: V1 vs A -0.055  vs D -0.084  V0 vs A -0.036
cu  2 r 0.5: V1 vs A -0.011  vs D -0.040  V0 vs A -0.015
cu  2 r 1.0: V1 vs A -0.003  vs D -0.015  V0 vs A -0.005
cu  5 r 0.0: V1 vs A -0.056  vs D -0.087  V0 vs A -0.036
cu  5 r 0.5: V1 vs A -0.015  vs D -0.060  V0 vs A -0.017
cu  5 r 1.0: V1 vs A -0.004  vs D -0.027  V0 vs A -0.007
cu 10 r 0.0: V1 vs A -0.056  vs D -0.088  V0 vs A -0.036
cu 10 r 0.5: V1 vs A -0.018  vs D -0.079  V0 vs A -0.020
cu 10 r 1.0: V1 vs A -0.006  vs D -0.043  V0 vs A -0.009

per-dataset mean cost (primary), tasks T4-T6
T4
arm               A       D       M      V0      V1
ds                                                 
electricity  27.656  27.044  22.181  22.312  21.719
solar        74.338  72.912  57.212  53.888  52.019
traffic      16.931  15.700   6.131   6.725   7.088
T5
arm               A       D       M      V0      V1
ds                                                 
electricity  11.321  11.175  10.901   6.551   6.551
solar         4.596   4.168   3.024   3.018   3.018
traffic      18.746  18.591  17.991  12.770  12.770
T6
arm               A       D      M     V0     V1
ds                                              
electricity  10.008   8.855  5.463  6.244  6.244
solar         4.088   3.430  2.066  2.664  2.664
traffic      14.498  13.251  5.692  9.006  9.006
```
