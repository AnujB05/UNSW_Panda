# LS22 findings (2026-11-29)

Pre-registered H1-H4 all passed (see prereg). 48 cells = 6 datasets x 4 bases x 2 seeds. ETT/weather eval windows are dev-reused (not clean); ETTm1/m2 not run; seed 0 of electricity/traffic/solar reuses LS18/19/21 runs; seeds vary fit-window sampling and UEC init only.

```
cells 48 (datasets ['ETTh1', 'ETTh2', 'electricity', 'solar', 'traffic', 'weather'], seeds [np.int64(0), np.int64(1)])
UEC           median c -0.011 mean c -0.028 | median Q 0.87 mean Q 0.84 | c<0 0.71 Q<=.8 0.35
STACK         median c -0.044 mean c -0.079 | median Q 0.80 mean Q 0.86 | c<0 0.77 Q<=.8 0.50
L1STACK       median c -0.079 mean c -0.134 | median Q 0.78 mean Q 0.80 | c<0 0.88 Q<=.8 0.52
OURS          median c +0.007 mean c +0.000 | median Q 0.51 mean Q 0.53 | c<0 0.38 Q<=.8 0.96
L1STACK_OURS  median c -0.044 mean c -0.113 | median Q 0.46 mean Q 0.48 | c<0 0.77 Q<=.8 0.96
H1 True (c<0 0.77; med c COMB -0.044 vs UEC -0.011)
H2 True (Q<=.8 0.96, med Q 0.46)
H3 True (1.00)
H4 True (0.88)

per dataset (median over bases and seeds)
             UEC_c  UEC_Q  STACK_c  STACK_Q  L1STACK_OURS_c  L1STACK_OURS_Q  OURS_c  OURS_Q
ds                                                                                         
ETTh1       -0.006  0.828   -0.033    0.725          -0.004           0.463   0.009   0.502
ETTh2        0.006  0.925   -0.022    0.739          -0.004           0.524   0.013   0.511
electricity -0.051  0.864   -0.097    0.841          -0.110           0.433   0.003   0.525
solar       -0.023  0.825   -0.169    0.849          -0.371           0.391  -0.034   0.514
traffic     -0.057  0.754   -0.121    0.801          -0.103           0.392   0.008   0.492
weather     -0.014  0.879   -0.034    0.896          -0.068           0.571   0.002   0.595

per base (median)
             UEC_c  UEC_Q  L1STACK_OURS_c  L1STACK_OURS_Q
base                                                     
B1_panda    -0.032  0.743          -0.226           0.334
B2_seasonal  0.002  0.912          -0.004           0.617
B3_ridge    -0.026  0.842          -0.079           0.439
B4_s0       -0.018  0.874          -0.066           0.456

seed consistency (median COMB c, Q by seed)
      L1STACK_OURS_c  L1STACK_OURS_Q  UEC_c
seed                                       
0             -0.042           0.462 -0.009
1             -0.044           0.464 -0.013

panda-base cells
         ds  seed  UEC_c  UEC_Q  L1STACK_OURS_c  L1STACK_OURS_Q  OURS_c  OURS_Q
      ETTh1     0 -0.003  0.969          -0.137           0.318   0.011   0.417
      ETTh1     1  0.000  0.756          -0.140           0.320   0.011   0.417
      ETTh2     0 -0.003  0.986          -0.024           0.412   0.013   0.440
      ETTh2     1 -0.003  0.975          -0.028           0.411   0.013   0.440
electricity     0 -0.121  0.628          -0.374           0.296   0.008   0.437
electricity     1 -0.152  0.731          -0.375           0.297   0.008   0.437
      solar     0 -0.043  0.694          -0.511           0.347  -0.006   0.478
      solar     1 -0.041  0.709          -0.511           0.348  -0.006   0.478
    traffic     0 -0.168  0.673          -0.311           0.272   0.006   0.431
    traffic     1 -0.159  0.688          -0.312           0.273   0.006   0.431
    weather     0 -0.024  0.818          -0.135           0.500   0.008   0.524
    weather     1 -0.023  0.843          -0.138           0.505   0.008   0.524

COMB harm cells (c>0.02):
         ds        base  seed  L1STACK_OURS_c  L1STACK_OURS_Q
      ETTh1       B4_s0     0           0.033           0.473
      ETTh1       B4_s0     1           0.030           0.475
      ETTh2       B4_s0     0           0.026           0.537
      ETTh2       B4_s0     1           0.022           0.535
electricity B2_seasonal     0           0.037           0.607
electricity B2_seasonal     1           0.035           0.607
```

Deviations: none to thresholds. Note: H4 passed at 0.88 but ETT net-base (+0.02-0.03) and electricity seasonal-base (+0.035) cells are harmed; ETT/weather gains over base are small outside the panda base (median c ~ -0.004 on ETT).
