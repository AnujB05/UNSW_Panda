# CORRECTION — the FIRST single-system control (v1) is INVALID  (historical record; corrected results are in claude/Curve-and-single-system-findings-2026-11-23.md)

Updated 2026-11-23. READ THIS BEFORE USING ANY v1 SINGLE-SYSTEM NUMBER (A1/A2/A3/P3, readings S1–S4). The merged findings doc has been rewritten with the corrected (v2) results; this file explains what was wrong with v1.

## Problem 1: sampling-interval (dt) shift in the held-out split (affects A2, A3, P3)
- v1 held out "the last 20% of PSYS[system]". PSYS concatenates trajectories as [level 1 (6), level 3 (12), level 9 (6)] = 24, so the 5 held-out trajectories were all level 9 and the 19 training trajectories were 6 level-1 + 12 level-3 + 1 level-9.
- dt per level (pool_meta.json): Bouali 0.253/0.253/0.253; Rabinovich 0.027/0.081/0.201 (held-out dt 2.5–7x the training dt); SprottH 0.202/0.202/0.599 (held-out dt 3x).
- So the A2 (Rabinovich) and A3 (SprottH) "in-system" results mixed model behaviour with a train/test sampling-rate shift.

## Problem 2: DUPLICATE TRAJECTORIES across levels (affects A1 — the one result that looked strong)
- Verified on the stored data: Bouali level-1 and level-9 arrays are exactly identical (np.array_equal, 12 of 12 trajectories; same dt and same integration seed). Bouali level 3 differs (no identical trajectory).
- v1 held-out Bouali = level-9 trajectories 1–5, which are exact copies of level-1 trajectories 1–5 that were in the TRAINING set. So A1's v1 result (h32 in-system true/surr 0.682, true/shuf 0.619 at step 4000) is memorisation of training trajectories, not generalisation.
- Corrected rerun (v2, no leak), A1 at step 4000: true/surr 0.959, true/shuf 0.772 (all levels).
- Scope: systems whose dt is identical at level 1 and level 9 are likely duplicated. From pool_meta.json: Bouali, DequanLi, Tsucs2 (3 of 45 three-level pretraining systems). Only Bouali was verified by array comparison. Effect on the pooled bank: those systems have each of 6 trajectories twice (less diversity, not a held-out leak); dev systems are not in the pretraining bank, so the confirm13 dev-system results and the curve analysis on dev are not affected. The "seen" evaluation is by design on trajectories in the bank.

## Status of the v1 readings
- v1 A1/A2/A3/P3 numbers: do NOT use. v1 S1–S4 readings: INVALID.
- Still valid: confirm13 and the curve analysis on dev (flat dev h32 ratio ~0.89 from step 500 to 12000 for 0.25M; 1.25M no better at equal steps).

## Fix (v2, level-matched, duplicate-free) — DONE
- c13_single2.py: held-out = level 1 traj 5, level 3 trajs 9–11, level 9 traj 5 (Bouali's level-1/level-9 copy of traj 5 are both held out); train = the other 19; results also per level. Includes the oracle-headroom (analog forecast) check. All four arms finished at 4000 steps (seed 0). Results: see the findings doc.
- Still to do: duplicate check for DequanLi and Tsucs2, and a general uniqueness check on every bank/eval pair.
