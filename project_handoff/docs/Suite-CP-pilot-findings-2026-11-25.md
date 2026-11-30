# Suite CP pilot (Panda forecast as input) – findings, 2026-11-25
Run: suite.py stage `cp`, 6 arms x 2 seeds (S_T1, S_T2, S_T3, P, PID, SH), 30k train windows/type, plateau stopping, T3 = ETT-only old split (28 series; matched with NP pilot). Rules: Suite-run-manifest + Oracle-router-design + Outside-review-3 (set before numbers). Metric: teacher-forced first chunk (h128) MAE, context-sd units, mean over held-out series; T1 42 dev chaotic systems, T2 12 series/4 held-out families, T3 28 ETT series. Seeds 0/1 spread <=~1.5% except PID/SH on T2 (see below).

| arm (seed mean) | T1 | T2 | T3 | ratio to Panda T1/T2/T3 |
|---|---|---|---|---|
| raw Panda | 0.396 | 0.137 | 0.813 | 1/1/1 |
| pooled ridge G | 0.845 | 0.861 | 0.798 | |
| P | 0.431 | 0.173 | 0.755 | 1.09/1.26/0.93 |
| PID (FiLM) | 0.416 | 0.603 | 0.752 | 1.05/4.4/0.93 |
| SH | 0.420 | 0.461 | 0.751 | 1.06/3.4/0.92 |
| S_T1 | 0.421 | 0.169 | 0.804 | 1.06/1.23/0.99 |
| S_T2 | 0.987 | 1.118 | 1.073 | 2.5/8.1/1.32 |
| S_T3 | 0.805 | 0.834 | 0.735 | 2.0/6.1/0.90 |

## Observations (data)
1. No corrector arm beats raw Panda on T1 (chaotic) or T2 (held-out non-chaotic families). Best on T1: PID 0.416 vs Panda 0.396 (+5%). Best on T2: S_T1 0.169 vs Panda 0.137 (+23%).
2. On T3 (ETT) all arms except S_T1/S_T2 beat Panda by 7-10%; best S_T3 0.735 (-9.7%). 89-93% of ETT series are better than Panda under the T3-trained/pooled arms.
3. Per-series oracle over {Panda, all arms} (upper bound; selection on eval, optimistic): T1 -0.8%, T2 0.0%, T3 -10.5%.
4. Forecast effect (CP/NP, same arm): T1 ~0.50-0.54, T2 0.21 (P, S_T1), T3 0.92-0.98. On ETT the forecast adds only 2-8% over the no-Panda net (S_T3: 1.6%), consistent with the earlier ablation (net's gain on ETT is mostly not from Panda).
5. Type conditioning hurts out-of-family: PID/SH collapse on T2 (4.4x/3.4x Panda; seed spread large 0.57-0.64 / 0.45-0.47) while P without type id is 1.26x. S_T2 (trained only on T2 families) is 8x Panda on held-out T2 families.
6. Specialist S_T3 is 2.0x/6.1x Panda off-type (negative transfer); P/PID/SH are fine on T3.

## Design caveat that limits interpretation (important)
All CP arms use the identical output form y = last + G(x) + Delta(x, F-G), G = ridge fit on the arm's own training data. This was chosen to keep NP/CP twins identical, but it means the net must learn to cancel G to recover Panda's forecast. When G is poor off-distribution (held-out T2 families; chaotic T1) the net must undo it; arms trained on few families (S_T2, and type-conditioned heads) fail exactly where G fails. So the "corrector loses to Panda on T1/T2" result may be partly caused by the G-base parametrisation rather than by the corrector concept. Earlier CP2 (base = Panda forecast, residual L1) was do-no-harm on ETT (0.78-0.96x Panda). This suite therefore does NOT test the Panda-as-base corrector on T1/T2. Not isolated; needs an F-base twin.

## Interpretations (hypotheses)
- H1 (medium): the G+Delta form handicaps CP on T1/T2 (alternatives: H2 Panda is simply far stronger than a 0.25M net on synthetic short-horizon dynamics and cannot be improved from 30k windows; H3 T1 train/stop/eval systems differ so much that anything learned on train systems cannot improve held-out ones; H4 teacher-forced first chunk is too easy for Panda on synthetic systems and gains would only appear at long rollout).
- H5 (low-medium): type labels as input harm generalisation to held-out families (supported by PID/SH T2 vs P), i.e. an oracle type router may be worse than no routing for unseen families.
- Gain on ETT (-7..-10%) is real across seeds at first chunk, but Panda is weak on ETT relative to a ridge (0.813 vs 0.798) so "beating Panda" there is a low bar; vs best in-domain nets (S_T3 NP 0.746) the extra from Panda is 1.5%.
## Confidence
- No arm beats Panda on T1/T2 under this design: high (consistent across 5 arms, 2 seeds), but design-conditional (see caveat).
- ETT gain over Panda: high at first chunk; long-horizon untested here.
- Type conditioning hurts on unseen families: medium (one dataset split, 12 series).
## Status of other queued runs
NP v2 (with weather, 49 T3 series) running; v2 NP so far (S_T1/S_T2): T3 numbers include weather; Exp 0 v2 reran with weather: diagonal gains T1 +0.026, T2 -0.30, T3 +0.049; off-diagonal negative -> linear residual probe uninformative.
