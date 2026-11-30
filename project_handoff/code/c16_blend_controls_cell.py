# CELL 16 [BLEND CONTROLS] -- reads results_confirm11/real_roll_<ds>.npz saved by cell 15; NO Panda calls, ~1 min. Paste in the same kernel (needs OUT, np, pd, math).
# Question: the fixed 0.5/0.5 blends of Panda with seasonal-naive / ridge beat Panda in 16/16 cells. WHY?  Competing explanations:
#   E1 ensemble/variance reduction: averaging any two partly independent forecasts lowers MSE;   E2 shrinkage: Panda's amplitude is too large, any pull toward the context mean helps;
#   E3 complementary information: the in-context members add seasonal/linear structure Panda lacks;   E4 Panda contributes nothing: the in-context members alone do the work.
# Controls (all fixed now, nothing tuned; context is z-scored so the context mean is 0):
#   rs        = (ridge_ar + snaive_d)/2                         (no Panda)                 -> E4
#   shr       = 0.5*Panda + 0.5*0                               (pure shrinkage)           -> E2
#   pho       = 0.5*Panda + 0.5*hold                            (average with a trivial anchor) -> E1/E2
#   ps_wrong  = 0.5*Panda + 0.5*snaive with a WRONG period (p_wrong = 37 for hourly-type, 53 for 15-min data, neither a divisor of the true cycle) -> E3 vs E1
# Pre-stated readings (cells = dataset x horizon, ratio = MSE / MSE of the reference, mean over windows):
#   E4 supported if blend_prs is within 3% of rs (ratio 0.97-1.03) in >= 70% of cells (Panda adds ~nothing).  Panda 'adds value' if blend_prs < 0.97 x rs in >= 70% of cells.
#   E2 supported if shr < 0.95 x Panda in >= 70% of cells.   E3 supported if ps_blend beats ps_wrong by > 3% in >= 70% of cells.   Differences < 3% are not read.
import glob
HZS_ = (96, 192, 336, 720); NAMES_ = [os.path.basename(f)[10:-4] for f in sorted(glob.glob(os.path.join(OUT, "real_roll_*.npz")))]
def _per(x, d): e = (x[:, :720] - d["fut"]) * d["sr"]; return {h: (e[:, :h] ** 2).mean((1, 2)) for h in HZS_}
CT = {}; W = {}
for nm in NAMES_:
    d = dict(np.load(os.path.join(OUT, f"real_roll_{nm}.npz"))); pwrong = 53 if nm.startswith("ETTm") else 37
    sw = np.stack([np.tile(c[-pwrong:], (math.ceil(720 / pwrong), 1))[:720] for c in d["ctx"]]).astype(np.float32)
    A = dict(panda=d["panda"], ridge_ar=d["ridge_ar"], snaive_d=d["snaive_d"], blend_ps=d["blend_ps"], blend_prs=d["blend_prs"], blend_pr=d["blend_pr"],
             rs=0.5 * (d["ridge_ar"] + d["snaive_d"]), shr=0.5 * d["panda"], pho=0.5 * (d["panda"] + d["hold"]), ps_wrong=0.5 * (d["panda"] + sw))
    W[nm] = {a: _per(v, d) for a, v in A.items()}
def mm(n, a, h): return float(np.mean(W[n][a][h]))
cells = [(n, h) for n in NAMES_ for h in HZS_]
print("MSE (train-standardised), mean over windows")
for n in NAMES_: print(f"\n{n}\n" + pd.DataFrame({a: [mm(n, a, h) for h in HZS_] for a in W[n]}, index=[f"h{h}" for h in HZS_]).T.round(3).to_string())
def frac(num, den, thr, lt=True):
    r = np.array([mm(n, num, h) / mm(n, den, h) for n, h in cells]); return float(np.mean(r < thr) if lt else np.mean((r >= 0.97) & (r <= 1.03))), float(np.median(r))
f4, m4 = frac("blend_prs", "rs", 0.97); w4, _ = frac("blend_prs", "rs", None, lt=False)
print(f"\nPanda's contribution: blend_prs / rs: median {m4:.3f} | cells < 0.97: {f4:.0%} | cells within 3%: {w4:.0%} =>", "Panda ADDS value to the in-context blend" if f4 >= 0.7 else ("E4 SUPPORTED: Panda adds ~nothing" if w4 >= 0.7 else "mixed"))
f2, m2 = frac("shr", "panda", 0.95); print(f"E2 shrinkage: shr / Panda: median {m2:.3f} | cells < 0.95: {f2:.0%} =>", "SUPPORTED (pure shrinkage already helps)" if f2 >= 0.7 else "not supported")
f1, m1 = frac("pho", "panda", 0.95); print(f"E1/E2 anchor: pho / Panda: median {m1:.3f} | cells < 0.95: {f1:.0%}")
f3, m3 = frac("blend_ps", "ps_wrong", 0.97); print(f"E3 seasonal information: blend_ps / ps_wrong: median {m3:.3f} | cells < 0.97: {f3:.0%} =>", "SUPPORTED (correct period matters)" if f3 >= 0.7 else "not supported (averaging/shrinkage may explain the gain)")
print("\nratios vs Panda by cell:", {a: {f"{n}_h{h}": round(mm(n, a, h) / mm(n, 'panda', h), 2) for n, h in cells} for a in ("rs", "shr", "pho", "ps_wrong")})
