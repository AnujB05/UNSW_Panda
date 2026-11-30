# LS25 findings (2026-11-29)

Pre-registered readings: P1 (peak, C vs variance-matched D) PASS (+29.9% [28.0,31.8], 100% of series). P2 (C vs max-matched M) FAIL (+0.7% [-0.1,+2.0]; M matches C => peak inflation). P3 (C vs base A) PASS (+35.9%). P4 (time-varying reserve, C vs D / A) FAIL: C is worse (-6.2% vs D, -1.7% vs A; 7% / 38% of series favour C). Beats iid noise only. Sign consistent across ratios 2,5,10. Interpretation per frozen table: 'C beats D but not M => peak inflation'; 'C wins peak, not reserve => magnitude yes, timing no (H1 partial)'; H3 (structure beyond scale) not supported. Caveats: windows dev-reused, not confirmatory; M is a hindsight-informed control (uses projected max); no calibrated-margin baseline (K = max F + m learned on history) was included and could match the peak result; series within a dataset are correlated so CIs are optimistic; cost parameters simplistic. Dev datasets (ETTh1/h2/weather) show same pattern.

```
== PRIMARY (peak, FB, cu=5)
peak base FB    cu  5 r 0.0 C vs D: reduction +0.299 [+0.280,+0.318] series favour 1.00 worst-ds -0.265 PASS True
peak base FB    cu  5 r 0.0 C vs M: reduction +0.007 [-0.001,+0.020] series favour 0.07 worst-ds +0.001 PASS False
peak base FB    cu  5 r 0.0 C vs A: reduction +0.359 [+0.339,+0.377] series favour 1.00 worst-ds -0.346 PASS True
peak base FB    cu  5 r 0.0 C vs N: reduction +0.101 [+0.060,+0.135] series favour 0.65 worst-ds +0.019 PASS True

== Task B reserve (FB, cu=5, r=0.5)
res  base FB    cu  5 r 0.5 C vs D: reduction -0.062 [-0.071,-0.054] series favour 0.07 worst-ds +0.090 PASS False
res  base FB    cu  5 r 0.5 C vs M: reduction +0.009 [-0.036,+0.049] series favour 0.35 worst-ds +0.143 PASS False
res  base FB    cu  5 r 0.5 C vs A: reduction -0.017 [-0.031,-0.005] series favour 0.38 worst-ds +0.060 PASS False
res  base FB    cu  5 r 0.5 C vs N: reduction +0.051 [+0.036,+0.066] series favour 0.83 worst-ds -0.015 PASS True

== sensitivity: ratios / r (FB), C vs D and C vs A
peak base FB    cu  2 r 0.0 C vs D: reduction +0.284 [+0.263,+0.304] series favour 1.00 worst-ds -0.249 PASS True
peak base FB    cu  2 r 0.0 C vs A: reduction +0.346 [+0.325,+0.365] series favour 1.00 worst-ds -0.334 PASS True
peak base FB    cu  5 r 0.0 C vs D: reduction +0.299 [+0.280,+0.320] series favour 1.00 worst-ds -0.265 PASS True
peak base FB    cu  5 r 0.0 C vs A: reduction +0.359 [+0.338,+0.376] series favour 1.00 worst-ds -0.346 PASS True
peak base FB    cu 10 r 0.0 C vs D: reduction +0.304 [+0.285,+0.324] series favour 1.00 worst-ds -0.270 PASS True
peak base FB    cu 10 r 0.0 C vs A: reduction +0.363 [+0.344,+0.383] series favour 1.00 worst-ds -0.351 PASS True
res  base FB    cu  2 r 0.0 C vs D: reduction -0.065 [-0.077,-0.053] series favour 0.15 worst-ds +0.100 PASS False
res  base FB    cu  2 r 0.0 C vs A: reduction -0.036 [-0.049,-0.024] series favour 0.33 worst-ds +0.073 PASS False
res  base FB    cu  2 r 0.5 C vs D: reduction -0.043 [-0.050,-0.037] series favour 0.13 worst-ds +0.068 PASS False
res  base FB    cu  2 r 0.5 C vs A: reduction -0.015 [-0.023,-0.006] series favour 0.40 worst-ds +0.047 PASS False
res  base FB    cu  2 r 1.0 C vs D: reduction -0.018 [-0.022,-0.014] series favour 0.17 worst-ds +0.030 PASS False
res  base FB    cu  2 r 1.0 C vs A: reduction -0.005 [-0.010,-0.001] series favour 0.47 worst-ds +0.020 PASS False
res  base FB    cu  5 r 0.0 C vs D: reduction -0.066 [-0.080,-0.052] series favour 0.08 worst-ds +0.088 PASS False
res  base FB    cu  5 r 0.0 C vs A: reduction -0.036 [-0.049,-0.023] series favour 0.30 worst-ds +0.061 PASS False
res  base FB    cu  5 r 0.5 C vs D: reduction -0.062 [-0.071,-0.054] series favour 0.07 worst-ds +0.090 PASS False
res  base FB    cu  5 r 0.5 C vs A: reduction -0.017 [-0.030,-0.004] series favour 0.38 worst-ds +0.060 PASS False
res  base FB    cu  5 r 1.0 C vs D: reduction -0.030 [-0.034,-0.025] series favour 0.08 worst-ds +0.048 PASS False
res  base FB    cu  5 r 1.0 C vs A: reduction -0.007 [-0.014,-0.000] series favour 0.40 worst-ds +0.031 PASS False
res  base FB    cu 10 r 0.0 C vs D: reduction -0.068 [-0.084,-0.053] series favour 0.08 worst-ds +0.084 PASS False
res  base FB    cu 10 r 0.0 C vs A: reduction -0.036 [-0.050,-0.021] series favour 0.30 worst-ds +0.058 PASS False
res  base FB    cu 10 r 0.5 C vs D: reduction -0.081 [-0.092,-0.070] series favour 0.03 worst-ds +0.107 PASS False
res  base FB    cu 10 r 0.5 C vs A: reduction -0.020 [-0.036,-0.003] series favour 0.38 worst-ds +0.070 PASS False
res  base FB    cu 10 r 1.0 C vs D: reduction -0.046 [-0.052,-0.039] series favour 0.03 worst-ds +0.068 PASS False
res  base FB    cu 10 r 1.0 C vs A: reduction -0.009 [-0.019,+0.002] series favour 0.40 worst-ds +0.043 PASS False

== other bases (cu=5) C vs D, C vs A
peak base panda cu  5 r 0.0 C vs D: reduction +0.148 [+0.108,+0.179] series favour 0.82 worst-ds -0.080 PASS True
peak base panda cu  5 r 0.0 C vs A: reduction +0.390 [+0.376,+0.404] series favour 1.00 worst-ds -0.384 PASS True
res  base panda cu  5 r 0.5 C vs D: reduction +0.010 [+0.001,+0.019] series favour 0.57 worst-ds -0.001 PASS False
res  base panda cu  5 r 0.5 C vs A: reduction -0.001 [-0.016,+0.013] series favour 0.48 worst-ds +0.015 PASS False
peak base seas  cu  5 r 0.0 C vs D: reduction +0.317 [+0.296,+0.339] series favour 1.00 worst-ds -0.286 PASS True
peak base seas  cu  5 r 0.0 C vs A: reduction +0.322 [+0.297,+0.344] series favour 1.00 worst-ds -0.308 PASS True
res  base seas  cu  5 r 0.5 C vs D: reduction -0.065 [-0.076,-0.053] series favour 0.07 worst-ds +0.085 PASS False
res  base seas  cu  5 r 0.5 C vs A: reduction -0.063 [-0.075,-0.050] series favour 0.05 worst-ds +0.079 PASS False

== mean cost by arm, FB, peak cu=5 / res r=.5 cu=5 (primary datasets, series mean) and oracle gap
peak arm               A      C       D      M       N    O
ds                                                    
electricity   6.658  4.326   6.041  4.422   4.655  0.0
solar         3.964  2.591   3.524  2.591   2.543  0.0
traffic      13.498  8.369  12.815  8.360  11.197  0.0
res arm              A      C      D      M      N    O
ds                                                 
electricity  1.264  1.340  1.229  1.300  1.360  0.5
solar        0.913  0.893  0.864  0.782  0.951  0.5
traffic      1.058  1.073  1.010  1.344  1.162  0.5

== dev datasets (not in pass/fail), FB cu=5, C vs A / C vs D mean-cost reduction
ETTh1 peak C vs A +0.336  C vs D +0.228
ETTh1 res C vs A -0.060  C vs D -0.047
ETTh2 peak C vs A +0.275  C vs D +0.125
ETTh2 res C vs A -0.003  C vs D +0.000
weather peak C vs A +0.248  C vs D +0.173
weather res C vs A -0.006  C vs D +0.011
```
