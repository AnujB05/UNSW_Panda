# LS26 findings (2026-11-29)

Pre-registered: Check 1 SCALE-EXPLAINS = False (variance-matched reaches 17% of the projection's Q gain, median; max-matched 25/-17/28%). Check 2 TIMING-BOTTLENECK = False: with true phases the projection beats the unmodified forecast on reserve (+7.0% [4.8,9.1], 70% of series) but not variance-matched (+0.3% [-1.3,1.9]); dataset-mixed (traffic better, electricity/solar worse). Check 3 SCENARIO-USE benefit = False and reversed: the projection WORSENS the storage-range distribution (W1 105 vs 75 electricity, 21 vs 14 traffic, ETT/weather worse; solar tie); all arms understate storage range (mean -45% base, -63% projected). Mechanism NOT tested: hypothesis that rank-remapping to the context's quantiles removes level shifts/trend that drive cumulative storage need (context != future distribution). Caveats: dev-reused windows, correlated series, 8 windows per series, simplistic decisions.

```
== Check 1: Q (vs A) and c by arm
electricity C: Q 0.59 c +0.034 D: Q 0.93 c -0.015 M: Q 0.90 c +0.039 N: Q 0.75 c +0.067
traffic     C: Q 0.56 c +0.040 D: Q 0.93 c -0.011 M: Q 1.07 c +0.274 N: Q 0.69 c +0.097
solar       C: Q 0.74 c -0.037 D: Q 0.95 c -0.012 M: Q 0.93 c +0.027 N: Q 1.20 c +0.085
ETTh1       C: Q 0.57 c +0.017 D: Q 0.89 c -0.002 M: Q 0.86 c +0.053 N: Q 0.62 c +0.038
ETTh2       C: Q 0.58 c +0.001 D: Q 0.90 c +0.005 M: Q 0.86 c +0.017 N: Q 0.65 c +0.019
weather     C: Q 0.72 c +0.001 D: Q 0.94 c +0.007 M: Q 0.95 c +0.057 N: Q 1.15 c +0.048
share of C's Q gain reached by D (primary): [0.16 0.17 0.19] median 0.17 -> SCALE-EXPLAINS False
same for M: [ 0.25 -0.17  0.28]

== Check 2: phase swap (reserve r=.5, cu=5) and peak
res  C     vs A    : reduction -0.017 [-0.031,-0.004] series favour 0.38
res  C     vs D    : reduction -0.062 [-0.071,-0.054] series favour 0.07
res  C_op  vs A_op : reduction +0.070 [+0.048,+0.091] series favour 0.70
res  C_op  vs D_op : reduction +0.003 [-0.013,+0.019] series favour 0.35
peak C     vs A    : reduction +0.359 [+0.340,+0.378] series favour 1.00
peak C     vs D    : reduction +0.299 [+0.280,+0.318] series favour 1.00
peak C_op  vs A_op : reduction +0.357 [+0.335,+0.376] series favour 1.00
peak C_op  vs D_op : reduction +0.259 [+0.238,+0.280] series favour 1.00
TIMING-BOTTLENECK: False
mean cost reserve by arm (primary):
arm              A      C      D   A_op   C_op   D_op    O
ds                                                        
electricity  1.264  1.340  1.229  1.180  1.146  1.128  0.5
solar        0.913  0.893  0.864  0.778  0.753  0.707  0.5
traffic      1.058  1.073  1.010  0.971  0.827  0.910  0.5

== Check 3: scenario use, storage-range S distribution vs truth (W1, lower better) and rel err of mean/p90
electricity A: W 74.87 mean -0.45 p90 -0.37 C: W 105.31 mean -0.63 p90 -0.59 D: W 74.29 mean -0.45 p90 -0.36 M: W 71.44 mean -0.43 p90 -0.35 N: W 73.18 mean -0.44 p90 -0.37
traffic     A: W 13.73 mean -0.13 p90 +0.15 C: W 20.67 mean -0.35 p90 -0.25 D: W 13.57 mean -0.11 p90 +0.16 M: W 15.24 mean -0.01 p90 +0.24 N: W 12.45 mean -0.12 p90 +0.14
solar       A: W 50.76 mean -0.40 p90 -0.49 C: W 47.50 mean -0.38 p90 -0.51 D: W 47.70 mean -0.38 p90 -0.48 M: W 41.13 mean -0.33 p90 -0.44 N: W 50.64 mean -0.40 p90 -0.49
ETTh1       A: W 124.45 mean -0.56 p90 -0.54 C: W 151.99 mean -0.69 p90 -0.70 D: W 122.52 mean -0.56 p90 -0.54 M: W 119.56 mean -0.54 p90 -0.54 N: W 123.71 mean -0.56 p90 -0.56
ETTh2       A: W 207.37 mean -0.53 p90 -0.40 C: W 270.49 mean -0.68 p90 -0.64 D: W 205.06 mean -0.52 p90 -0.40 M: W 203.33 mean -0.51 p90 -0.40 N: W 206.49 mean -0.52 p90 -0.41
weather     A: W 251.20 mean -0.57 p90 -0.60 C: W 313.35 mean -0.71 p90 -0.76 D: W 248.46 mean -0.56 p90 -0.60 M: W 243.30 mean -0.55 p90 -0.60 N: W 250.97 mean -0.57 p90 -0.60
electricity W reduction C vs D -0.43 [-0.60,-0.31] ; C vs M -0.48 [-0.67,-0.36]
traffic     W reduction C vs D -0.44 [-1.07,+0.18] ; C vs M -0.32 [-1.09,+0.35]
solar       W reduction C vs D +0.00 [-0.01,+0.02] ; C vs M -0.15 [-0.20,-0.12]
SCENARIO-USE benefit: False
```
