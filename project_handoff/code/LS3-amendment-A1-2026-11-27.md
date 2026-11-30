# LS3 amendment A1 (2026-11-27, before any LS3 arm result is read): Q-a replaced by a window-level B-leakage check; full cross-fit demoted
Reason: reading lane_chaos.py/suite.py showed B (RP_S, anchor F) was trained on only the first NRP=2000 of the 12000 RO train windows per type (plus 400 stop windows). The LS pools use 8000 of the 12000 (rng 77, sorted), so only 1328 of 8000 pool windows per type (about 1/6) are windows B itself trained on; the other 6672 are fresh windows. Pool train and stop windows come from different segments (E/W: train = first 60% / 12 months, stop = later segment; C: T1 train vs val series), so the E B-shift (0.89) mixes B in-sample optimism with plain train-vs-stop segment shift.
Observation (B alone, abs error over the first h steps of the 768-step chain, normalised units; in-B = windows in B's training set, out-B = not; ratio in/out):
- C: h96 0.991, h384 1.004, h768 1.004 (stop pool 0.434/0.677/0.745).
- E: h96 1.005, h384 0.992, h768 0.965 (in-B 1.040, out-B 1.078, stop pool 1.206 at h768).
- W: h96 0.986, h384 1.008, h768 1.000.
Inference: window-level memorisation by B is small (<= 1.5% on C and W; 3.5% at h768 on E). Most of the E train-vs-stop gap (1.078 vs 1.206 at h768) is segment shift, not leakage. Not excluded: series-level leakage (B and the pools share the same series/segments; only a series-held-out cross-fit would address that), and segment shift hurting D on E/W eval windows.
Changes to the plan:
1. Q-a is reduced to this window-level check (done, no compute). The 2-fold series cross-fit (4-8 h) is not run in this round; it stays an option if a LS3 arm shows LS3-ADD.
2. Control added: if any arm shows LS3-ADD, re-train that arm on out-B windows only (the 6672 per type) before any claim; reading: the gain survives if it keeps its sign and >= half its size.
3. The LS3 prior for in-sample-driven ADD is lowered accordingly (alternative (i) in the prereg stays listed but is now a minor one); E segment shift is added as alternative (iv) for any E-specific result.
Confidence in the inference: medium (window-level only; one B seed).
