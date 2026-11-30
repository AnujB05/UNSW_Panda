# LS24 findings (2026-11-29)

Pre-registered: R1 FAIL for every runtime rule (none beats BEST1 by 0.02); R2 headroom exists (oracle -0.047 vs BEST1 -0.008, hindsight, per-window, optimistic); R3 EQ non-inferior at the median but +4.2% on seasonal-base cells. FB (disagreement fallback to seasonal, else backtest weights) matches the history-based BEST1 with no history (mean c -0.051 vs -0.052). 24 cells, LS22 seed-1 windows; ETT/weather dev-reused. Head convention = cell base head, so numbers differ from LS22/23.

```
cells 24
EQ      median c +0.001 mean c -0.025 | median Q 0.51
MED     median c -0.003 mean c -0.034 | median Q 0.50
BT      median c -0.009 mean c -0.035 | median Q 0.49
FB      median c -0.008 mean c -0.051 | median Q 0.48
BEST1   median c -0.008 mean c -0.052 | median Q 0.47
COMB    median c -0.008 mean c -0.057 | median Q 0.46
ORACLE  median c -0.047 mean c -0.078 | median Q 0.46

R2 headroom: ORACLE -0.047 vs BEST1 -0.008, diff -0.039 -> headroom exists (>=0.02): True
EQ    R1 pass False | c-BEST1 +0.009 | share of oracle gap closed (means) -1.02
MED   R1 pass False | c-BEST1 +0.005 | share of oracle gap closed (means) -0.66
BT    R1 pass False | c-BEST1 -0.001 | share of oracle gap closed (means) -0.63
FB    R1 pass False | c-BEST1 +0.000 | share of oracle gap closed (means) -0.02
COMB  R1 pass False | c-BEST1 -0.000 | share of oracle gap closed (means) 0.20
R3 EQ non-inferior: True

per dataset median c:
              EQ_c  MED_c   BT_c   FB_c  BEST1_c  COMB_c  ORACLE_c
ds                                                                
ETTh1        0.005  0.003  0.000  0.000   -0.004   0.008    -0.021
ETTh2        0.002  0.001  0.004  0.010    0.004   0.009    -0.030
electricity -0.002 -0.014 -0.026 -0.035   -0.043  -0.054    -0.058
solar       -0.095 -0.123 -0.109 -0.192   -0.193  -0.197    -0.204
traffic     -0.011 -0.024 -0.021 -0.020   -0.012  -0.039    -0.041
weather     -0.024 -0.025 -0.034 -0.036   -0.030  -0.037    -0.083

per base median c:
              EQ_c  MED_c   BT_c   FB_c  BEST1_c  COMB_c  ORACLE_c
base                                                              
B1_panda    -0.129 -0.134 -0.134 -0.134   -0.132  -0.138    -0.158
B2_seasonal  0.042  0.034  0.030  0.020    0.024   0.016    -0.007
B3_ridge     0.005  0.000 -0.008 -0.013   -0.018  -0.023    -0.037
B4_s0       -0.003 -0.011 -0.017 -0.027   -0.026  -0.037    -0.064
```
