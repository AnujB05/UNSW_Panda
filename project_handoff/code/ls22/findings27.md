# LS27 findings (2026-11-29)

Part A (diagnostic): tail level |m| explains almost all of the storage-range statistic (R2 0.84-0.995 across datasets); projection pulls the tail level toward the context mean (|m| electricity truth 0.40, base 0.23, projected 0.14); Spearman between |truth level| and S error 0.56-0.91. Part B pre-registered selection on dev picked V2 (low-band-preserving; V1 failed R4 on dev: reserve -3.2% vs A, limit -2%). On the primary datasets V2 FAILS R2 (peak benefit 0.285 vs required >= 0.309), so by the frozen rule NO variant is adopted. V1 (level-preserving) was NOT selected but meets R1-R4 on the primary: Q 0.64 (V0 0.63), peak cost -35.8% vs A (V0 -35.9%), storage W1 42.3 (A 46.5, V0 57.8), reserve -1.5% vs A. V1 is a post-hoc candidate requiring clean confirmation. Intervention evidence (V1 removes the storage loss) supports the level mechanism. Remaining: reserve loss vs variance-matched (-6%), peak benefit equals max-matched rescale (LS25). No decision shows a gain from distributional structure beyond rescaling. Caveats: dev-reused windows; storage statistic is nearly a level statistic.

```
== Part A diagnostics
         ds  abs_m_truth  abs_m_F  abs_m_C  rho_F  rho_C  R2_S_on_m
electricity        0.399    0.225    0.135  0.601  0.895      0.995
    traffic        0.104    0.121    0.073  0.419  0.561      0.981
      solar        0.196    0.099    0.060  0.822  0.879      0.836
      ETTh1        0.536    0.243    0.146  0.823  0.910      0.992
      ETTh2        0.919    0.486    0.292  0.560  0.784      0.965
    weather        1.050    0.485    0.291  0.749  0.854      0.979

== DEV (selection)
V0: Q 0.62 | peak cost red vs A +0.286 vs D +0.175 | reserve red vs A -0.023 vs D -0.012 | storage W1 245.3 (A 194.3, D 192.0)
V1: Q 0.63 | peak cost red vs A +0.282 vs D +0.170 | reserve red vs A -0.032 vs D -0.020 | storage W1 187.4 (A 194.3, D 192.0)
V2: Q 0.64 | peak cost red vs A +0.243 vs D +0.126 | reserve red vs A -0.020 vs D -0.008 | storage W1 192.8 (A 194.3, D 192.0)
dev requirements V1 {'R1': np.True_, 'R2': np.True_, 'R3': np.True_, 'R4': np.False_}
dev requirements V2 {'R1': np.True_, 'R2': np.True_, 'R3': np.True_, 'R4': np.True_}
SELECTED on dev: ['V2']

== PRIMARY (electricity, traffic, solar)
V0: Q 0.63 | peak cost red vs A +0.359 vs D +0.299 | reserve red vs A -0.017 vs D -0.062 | storage W1 57.8 (A 46.5, D 45.2)
V1: Q 0.64 | peak cost red vs A +0.358 vs D +0.298 | reserve red vs A -0.015 vs D -0.060 | storage W1 42.3 (A 46.5, D 45.2)
V2: Q 0.67 | peak cost red vs A +0.285 vs D +0.217 | reserve red vs A -0.015 vs D -0.060 | storage W1 46.0 (A 46.5, D 45.2)
primary requirements V1 {'R1': np.True_, 'R2': np.True_, 'R3': np.True_, 'R4': np.True_}
primary requirements V2 {'R1': np.True_, 'R2': np.False_, 'R3': np.True_, 'R4': np.True_}

per primary dataset: storage W1 by arm and reserve cost
electricity {'A': np.float64(74.9), 'D': np.float64(74.3), 'V0': np.float64(105.3), 'V1': np.float64(73.0), 'V2': np.float64(74.3)} peak-cost {'A': np.float64(6.66), 'V0': np.float64(4.33), 'V1': np.float64(4.34), 'V2': np.float64(4.51)} res-cost {'A': np.float64(1.264), 'V0': np.float64(1.34), 'V1': np.float64(1.309), 'V2': np.float64(1.298)}
traffic {'A': np.float64(13.7), 'D': np.float64(13.6), 'V0': np.float64(20.7), 'V1': np.float64(13.3), 'V2': np.float64(13.7)} peak-cost {'A': np.float64(13.5), 'V0': np.float64(8.37), 'V1': np.float64(8.45), 'V2': np.float64(8.82)} res-cost {'A': np.float64(1.058), 'V0': np.float64(1.073), 'V1': np.float64(1.079), 'V2': np.float64(1.075)}
solar {'A': np.float64(50.8), 'D': np.float64(47.7), 'V0': np.float64(47.5), 'V1': np.float64(40.5), 'V2': np.float64(49.9)} peak-cost {'A': np.float64(3.96), 'V0': np.float64(2.59), 'V1': np.float64(2.56), 'V2': np.float64(3.22)} res-cost {'A': np.float64(0.913), 'V0': np.float64(0.893), 'V1': np.float64(0.904), 'V2': np.float64(0.914)}
ETTh1 {'A': np.float64(124.5), 'D': np.float64(122.5), 'V0': np.float64(152.0), 'V1': np.float64(117.9), 'V2': np.float64(122.5)} peak-cost {'A': np.float64(9.08), 'V0': np.float64(6.03), 'V1': np.float64(6.03), 'V2': np.float64(6.28)} res-cost {'A': np.float64(1.61), 'V0': np.float64(1.707), 'V1': np.float64(1.687), 'V2': np.float64(1.676)}
ETTh2 {'A': np.float64(207.4), 'D': np.float64(205.1), 'V0': np.float64(270.5), 'V1': np.float64(199.8), 'V2': np.float64(206.0)} peak-cost {'A': np.float64(11.4), 'V0': np.float64(8.26), 'V1': np.float64(8.33), 'V2': np.float64(8.57)} res-cost {'A': np.float64(3.532), 'V0': np.float64(3.542), 'V1': np.float64(3.623), 'V2': np.float64(3.591)}
weather {'A': np.float64(251.2), 'D': np.float64(248.5), 'V0': np.float64(313.3), 'V1': np.float64(244.6), 'V2': np.float64(249.9)} peak-cost {'A': np.float64(11.4), 'V0': np.float64(8.57), 'V1': np.float64(8.64), 'V2': np.float64(9.43)} res-cost {'A': np.float64(3.171), 'V0': np.float64(3.191), 'V1': np.float64(3.24), 'V2': np.float64(3.174)}
```
