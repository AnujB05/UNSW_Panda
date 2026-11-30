# CELL 8 [G] -- READ-OUT.  Applies the pre-stated rules of the first cell to whatever has been computed; writes results_confirm13/c13_summary.txt.  Every verdict is printed with the numbers it rests on.
OUTL = []
def emit(s=""): print(s); OUTL.append(s)
def frac(x, f): x = np.asarray(x, float); x = x[np.isfinite(x)]; return (float(np.mean(f(x))) if len(x) else np.nan, len(x))
def ratio_rule(a, b, k, h, kind="crps", thr=0.9, label=""):
    """b/a per system (a, b arm names); returns (median ratio, share of systems with ratio <= thr, n)."""
    r = np.array([pwv(n, k, b, kind, h) / pwv(n, k, a, kind, h) for n in names if np.isfinite(pwv(n, k, b, kind, h)) and np.isfinite(pwv(n, k, a, kind, h))])
    if len(r) == 0: emit(f"  {label}: no data"); return None
    emit(f"  {label:70s} k={k:<2d} h={h:<3d} median ratio {np.median(r):.3f} | <= {thr}: {np.mean(r <= thr):.0%} | >= {1 / thr:.2f}: {np.mean(r >= 1 / thr):.0%} (n={len(r)})"); return (float(np.median(r)), float(np.mean(r <= thr)), len(r))
emit("======== confirm13 read-out (dev systems only; one seed; test split untouched) ========")
emit("\n--- P1: does the full-context generator USE its context beyond spectrum+marginal? (L1ch no forecast; CRPS ratios, lower = better; <= 0.9 on >= 70% = yes)")
P1 = {}
for k in EVAL_K:
    for h in (32, 128):
        P1[(k, h, "surr")] = ratio_rule("surr", "L1ch|nofc", k, h, label="L1ch / IAAFT surrogate (no-information null)"); P1[(k, h, "shuf")] = ratio_rule("L1ch|shufctx", "L1ch|nofc", k, h, label="L1ch true context / shuffled context (intervention)")
r1 = P1.get((1, 32, "surr")); r2 = P1.get((1, 32, "shuf"))
if r1 and r2: emit("P1 reading (k=1, h=32): " + ("context is used (beats both nulls)" if (r1[1] >= 0.7 and r2[1] >= 0.7) else "NOT shown to use context beyond the nulls (at least one null is within 10% on > 30% of systems)"))
emit("\n--- P2: does the forecast-conditioned model USE the forecast? (true vs shuffled forecast; vs no forecast)")
for fn, ks in (("ar", EVAL_K), ("panda", (1,))):
    for k in ks:
        for h in (32, 128):
            ratio_rule(f"L2ch|{fn}_shuf", f"L2ch|{fn}", k, h, label=f"L2ch true {fn} fc / shuffled {fn} fc"); ratio_rule("L2ch|nofc", f"L2ch|{fn}", k, h, label=f"L2ch with {fn} fc / same net without fc")
emit("\n--- P3: does the posterior ADD skill over the forecast it was given? (MAE of the 16-sample mean / MAE of the input forecast; <= 1.0 = no harm, gain <= 0.95, harm >= 1.05)")
for fn, ks in (("ar", EVAL_K), ("panda", (1,))):
    for k in ks:
        for h in (32, 128): ratio_rule(fn, f"L2ch|{fn}", k, h, kind="mae", thr=0.95, label=f"L2ch|{fn} mean read-out / {fn}")
emit("  (and L1ch, no forecast at all, vs ridge-AR and vs hold:)")
for k in EVAL_K:
    for h in (32, 128): ratio_rule("ar", "L1ch|nofc", k, h, kind="mae", thr=0.95, label="L1ch|nofc mean read-out / ar"); ratio_rule("hold", "L1ch|nofc", k, h, kind="mae", thr=0.95, label="L1ch|nofc mean read-out / hold")
emit("\n--- P4: whitening (L3ch vs L2ch)")
for k in EVAL_K: ratio_rule("L2ch|ar", "L3ch|ar", k, 128, thr=0.95, label="L3ch|ar / L2ch|ar  (CRPS)")
rr = [val(n, "v4_L3ch_h4", "D_H") / val(n, "v4_L2ch_h4", "D_H") for n in names]; emit(f"  rollout D_H  L3ch_h4 / L2ch_h4: median {np.nanmedian(rr):.3f}, <= 0.7 on {frac(rr, lambda x: x <= 0.7)[0]:.0%} (n={frac(rr, lambda x: x <= 0.7)[1]})")
rr = [val(n, "v4_L3ch_h4", "D_stsp") - val(n, "v4_L2ch_h4", "D_stsp") for n in names]; emit(f"  rollout D_stsp L3ch_h4 minus L2ch_h4: median {np.nanmedian(rr):+.2f} nat, lower by >= 0.5 on {frac(rr, lambda x: x <= -0.5)[0]:.0%}")
emit("\n--- P5: training distribution (L2mx vs L2ch)")
for k in EVAL_K: ratio_rule("L2ch|ar", "L2mx|ar", k, 128, thr=1.05, label="L2mx|ar / L2ch|ar on CHAOTIC dev (<= 1.05 = no harm)")
for dsn in sorted({k[0] for k in ETT}) if "ETT" in globals() else []:
    emit(f"  ETT {dsn}: MAE h128  hold {ev(dsn, 'hold'):.3f} ar {ev(dsn, 'ar'):.3f} panda {ev(dsn, 'panda'):.3f} | L2ch|panda {ev(dsn, 'L2ch|panda'):.3f} L2mx|panda {ev(dsn, 'L2mx|panda'):.3f} | L2ch|panda_shuf {ev(dsn, 'L2ch|panda_shuf'):.3f} L2mx|panda_shuf {ev(dsn, 'L2mx|panda_shuf'):.3f} | CRPS L2ch {ev(dsn, 'L2ch|panda', 'crps'):.3f} L2mx {ev(dsn, 'L2mx|panda', 'crps'):.3f} surr {ev(dsn, 'surr', 'crps'):.3f}")
if "ETT" in globals() and ETT:
    for a in ("L2ch|panda", "L2mx|panda"):
        rs = [ev(d, a) / ev(d, "panda") for d in sorted({k[0] for k in ETT}) if np.isfinite(ev(d, "panda"))]
        if rs: emit(f"  E1 do-no-harm on ETT: {a} MAE / Panda MAE at h128: " + ", ".join(f"{x:.3f}" for x in rs) + f"  (rule: <= 1.05 on >= 3 of 4)")
emit("\n--- P6: closed-loop distribution metrics vs the bar h4_iaaft (rule: lower than h4_iaaft on D_stsp, D_H, kl_rg AND cd_err on >= 70% of systems, copy >= 0.5)")
for mn, kind in ROLL_ARMS:
    arm = f"v4_{mn}_{kind}"; ok = []
    for n in names:
        if not np.isfinite(val(n, arm, "D_stsp")): continue
        ok.append(all(val(n, arm, m) < val(n, "h4_iaaft", m) for m in ("D_stsp", "D_H", "kl_rg", "cd_err")) and val(n, arm, "copy") >= 0.5)
    med = {m: np.nanmedian([val(n, arm, m) for n in names]) for m in ("D_stsp", "D_H", "kl_rg", "cd_err")}; emit(f"  {arm:18s} clears the bar on {np.mean(ok) if ok else np.nan:.0%} of {len(ok)} systems | medians {({k: round(v, 3) for k, v in med.items()})}  (bar: {({m: round(np.nanmedian([val(n, 'h4_iaaft', m) for n in names]), 3) for m in med})})")
emit("\n--- P7: visible-context length (L1ch; CRPS ratio full 512 / limited; <= 0.95 on >= 70% = long history helps)")
for k in EVAL_K:
    for kp in KEEPS[:-1]: ratio_rule(f"L1ch|keep{kp}", "L1ch|nofc", k, 128, thr=0.95, label=f"L1ch 512 visible / only last {kp} visible")
open(os.path.join(OUT, "c13_summary.txt"), "w").write("\n".join(OUTL)); print("\nwritten", os.path.join(OUT, "c13_summary.txt"))
