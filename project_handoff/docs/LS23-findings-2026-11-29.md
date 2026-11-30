# LS23 findings (2026-11-29)

Pre-registered readings: C1 FAIL, C2 met (Panda not needed in library), C3 net seed 1 FAIL (c<0 in 72% vs 75% required), net seed 2 pass. 36 cells (ETT/weather fit-seeds 0,1; elec/traffic/solar fit-seed 1 only). Medians differ from LS22 because the cell set differs (no seed-0 big-dataset cells). Net seeds share training data/recipe with seed 0.

```
cells 36
COMB          median c -0.019 mean c -0.087 | median Q 0.50
BEST1_OURS    median c -0.012 mean c -0.076 | median Q 0.48
NOPANDA_OURS  median c -0.017 mean c -0.087 | median Q 0.50
C1 False: COMB-BEST1 median c diff -0.007; cells COMB better by >0.01: 0.44, worse by >0.01: 0.22
C2: NOPANDA-COMB median c diff +0.002 (within .02: True)

per base median c (COMB / BEST1 / NOPANDA):
op           BEST1_OURS   COMB  NOPANDA_OURS
base                                        
B1_panda         -0.152 -0.138        -0.145
B2_seasonal       0.005 -0.004        -0.004
B3_ridge         -0.017 -0.061        -0.047
B4_s0            -0.003 -0.007        -0.006

per dataset:
op           BEST1_OURS   COMB  NOPANDA_OURS
ds                                          
ETTh1            -0.019 -0.004        -0.012
ETTh2             0.015 -0.004        -0.002
electricity      -0.090 -0.111        -0.111
solar            -0.369 -0.371        -0.372
traffic          -0.046 -0.104        -0.091
weather          -0.062 -0.068        -0.068

per dataset Q:
op           BEST1_OURS  COMB  NOPANDA_OURS
ds                                         
ETTh1              0.50  0.46          0.47
ETTh2              0.47  0.52          0.52
electricity        0.41  0.43          0.43
solar              0.39  0.39          0.39
traffic            0.38  0.39          0.39
weather            0.57  0.57          0.57

C3 net seeds
 net seed 1: c<0 0.72 Q<=.8 0.97 median c -0.022 (seed0 -0.019) median Q 0.50  -> pass False
 net seed 2: c<0 0.75 Q<=.8 0.97 median c -0.017 (seed0 -0.019) median Q 0.50  -> pass True
```
