# LS29 pre-registration: CLEAN confirmation of the combined pipeline (before any clean data is touched), 2026-11-29

## Frozen pipeline (v1.1; nothing below may change after clean data is opened)
1. Members: Panda (chained, 128-step chunks), ridge (chained), seasonal mean (period by the repo's pick_period), rollout net (assigned type: "E" if sampling interval >= 1 hour, "W" if < 1 hour; checkpoints RO_S_E_s0 / RO_S_W_s0 as used so far).
2. Selection (runtime, no history): FB rule of LS24 with tau = 0.2644: disagreement d = mean_k mean|F_k - median|/std(context) over the four member tails; if d > tau use the seasonal mean tail, else inverse-squared 128-step padded-backtest-MAE weights over the four.
3. Realism stage: V1 (level-preserving projection) at a = 0.4 on steps 385-768: tail = 0.6 F + 0.4 (P - mean(P) + mean(F)), P = projection of F onto context statistics (L.arm_projection(..., "000a")). Deployed V0 reported as a reference arm only.
4. Windows: context 512, horizon 768; for each series 8 evenly spaced windows from the LAST 20% of the series, z-normalised by context mean/std; at most 20 series per dataset (even spacing over columns with non-constant test segment).

## Data requirement
At least two datasets from families never used in development (previously used and therefore NOT clean: ETTh1/h2/m1/m2, weather, electricity, traffic, solar_AL, exchange, the 29 chaotic systems), each with series long enough for 1280 steps. Dataset identity, source, sampling interval and series selection recorded BEFORE any run. No tuning, no variant search, no threshold change.

## Arms
Seasonal mean; Panda; FB tail (A); D variance-matched; M max-matched; V0; V1. Decisions: the six tasks of LS28 with identical definitions and costs.

## Readings (primary, pooled equal weight over clean datasets; cluster bootstrap over series)
C1 REALISM: Q(V1 vs A, LS26 measure) <= 0.80 on every clean dataset, and median across datasets <= 0.70.
C2 NO-HARM (as LS28 B1): V1 vs A cost reduction >= -2% on every one of the six tasks (point estimate, pooled).
C3 DECISION VALUE: ramp reserve (T5): V1 beats both D and M by >= 5% with CI excluding 0 on >= 2 of the clean datasets (replication of the single LS28 finding); peak capacity (T1): V1 beats A by >= 5%.
C4 ACCURACY (descriptive prediction, not a pass/fail): c of the FB-plus-V1 forecast against the seasonal mean is within +/- 3% of zero in median; prediction from LS24 is a small positive cost.
Outcome table: C1 and C2 true => the realism stage and no-harm claim replicate. C3 T5 true => ramp-sizing value replicates; false => the LS28 ramp finding is not confirmed. If C1 or C2 fails on any clean dataset it is reported as a failure of the pipeline there, not dropped.
