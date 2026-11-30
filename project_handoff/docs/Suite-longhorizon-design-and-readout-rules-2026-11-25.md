# Suite v3: long-horizon rollouts + Panda-base twin – design and read-out rules (written BEFORE any v3 number)
Why: the CP pilot (Suite-CP-pilot-findings-2026-11-25) used teacher-forced first chunk (h128), where Panda has least headroom; objective is better long rollouts. Also its output form G+Delta may handicap CP off-distribution.

## Variants (same data, windows, seeds, optimiser, stopping, net as the pilot; only listed factor differs)
- NP: y = last + G(x) + Delta(x)                    [no Panda; G ridge on arm's own train data]
- CPG: y = last + G(x) + Delta(x, F-last-G)          [pilot form]
- CPF: y = last + (F-last) + Delta(x, F-last)        [Panda-base, residual form as earlier CP2]
Arms: S_T1, S_T3, P (pooled no id), PID (FiLM); seeds 0,1. Dropped for budget (pilot showed no gain / failure): SH, S_T2, PBIG. Checkpoints now saved (results_confirm13/suite/ck/).
Single-factor contrasts: CPG vs CPF = base parametrisation; NP vs CPG/CPF = Panda forecast use; S vs P = specialisation; P vs PID = type id.

## Evaluation (inference only on saved nets)
Chained rollouts to 768 steps (6 chunks) on held-out series, 8 evenly spaced windows/series (T1 42 dev systems, T2 12 series/4 held-out families, T3 28 ETT series, old split). CP arms re-call Panda on each arm's own corrected history every chunk. References: raw Panda chained, ridge-G chained, hold. Metrics: MAE at h96/192/336/720 (context-sd units, series-level means), and spread ratio = std(pred[336:768]) / std(truth[336:768]) (collapse-to-mean indicator; MAE alone rewards mean prediction on chaotic series).

## Pre-stated readings (type-level = mean over held-out series of the type; seed mean)
- L1 (beats Panda): arm <= 0.97x Panda at h336 AND h720 on the type mean AND better than Panda on >=60% of series of that type.
- L2 (do-no-harm): arm <= 1.03x Panda at h96,h192,h336,h720 on the type mean.
- L3 (base matters): CPF <= 0.97x CPG at h336 and h720 on type mean for the same arm on T1 or T2 -> G-base was a handicap.
- L4 (router worth it, oracle labels): S_t (or best of S_t/P/PID for type t) <= 0.97x the best type-agnostic option {Panda, P-CPF, P-NP} at h336 and h720 on >=2 of 3 types. Else the oracle type router is not supported by this design.
- L5 (Panda forecast used): CPF <= 0.97x NP at h336 and h720 on the type mean.
- L6 (collapse check): arm counts as beating Panda only if its spread ratio is within [0.5, 2] x Panda's spread ratio; otherwise flagged as mean-collapse.
Expectations stated now: L1 T1 low (10-20%), L1 T2 low (15%), L1 T3 medium-high (65%); L2 T1/T2 medium (CPF) / low (CPG); L3 medium (45%); L4 low-medium (30%); L5 T1/T2 high, T3 low (30%).
Caveats stated now: 2 seeds; 8 overlapping windows/series; ETT split is same channels/later months; T2 held-out only 12 series (4 families); chained Panda is the long-horizon reference; no test split touched; T1 are dev systems. Any outcome other than the readings above is reported as "no support", not reinterpreted.
