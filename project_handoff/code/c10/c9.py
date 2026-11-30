# CELL 9 -- P1 diagnostics from cached rollouts (no model calls).  Rules are in the markdown cell above.
BANDS = [(0, 20), (20, 100), (100, 400), (400, None)]; BN = ["B0 >179", "B1 36-179", "B2 9-36", "B3 <9"]
SEAMS = [c9.L * k for k in range(1, c9.K)]; W_ = 3
def _ps(x): return dmm.compute_and_smooth_power_spectrum(x, 20)              # the authors' smoothed, normalised spectrum
def dh_bands(gen, fut):
    """Returns (D_H^2 per band averaged over channels, power-share ratio gen/true per band, peak-mismatch rate, D_H = the authors' channel-mean Hellinger distance)."""
    H2 = np.zeros(4); sh = np.zeros(4); pk = []; cnt = 0; dh = []
    for d in range(fut.shape[1]):
        pt, pg = _ps(fut[:, d]), _ps(gen[:, d])
        if not (np.isfinite(pt).all() and np.isfinite(pg).all()): continue
        sq = 0.5 * (np.sqrt(pt) - np.sqrt(pg)) ** 2
        for b, (lo, hi) in enumerate(BANDS): H2[b] += sq[lo:hi].sum(); sh[b] += pg[lo:hi].sum() / (pt[lo:hi].sum() + 1e-12)
        pk.append(abs(int(np.argmax(pt)) - int(np.argmax(pg))) > 20); dh.append(np.sqrt(sq.sum())); cnt += 1
    return (H2 / cnt, sh / cnt, float(np.mean(pk)), float(np.mean(dh))) if cnt else (np.full(4, np.nan), np.full(4, np.nan), np.nan, np.nan)
def deseam(x):
    y = x.copy()
    for b in SEAMS:
        lo, hi = b - W_ - 1, b + W_; t = np.linspace(0, 1, hi - lo + 1)[1:-1][:, None]; y[lo + 1:hi] = y[lo] + t * (y[hi] - y[lo])
    return y
def jump_ratio(x):
    d = np.abs(np.diff(x, axis=0)).mean(1); return float(np.median(d[np.array(SEAMS) - 1]) / (np.median(d) + 1e-12))
# sanity: the band split must reproduce the authors' D_H exactly
_S = next(iter(R1.values())); _a = _S["arms"]["iaaft"][0]; assert abs(dh_bands(_a, _S["fut"][0])[3] - dmm.temporal_misalignment(_a, _S["fut"][0], smoothing=20)) < 1e-6, "band split != authors' D_H"
rowsA = []
for nm, S in R1.items():
    fut = S["fut"]
    for a, X in S["arms"].items():
        if a == "hold": continue
        per = []
        for i in range(len(fut)):
            H2, sh, pk, dh = dh_bands(X[i], fut[i]); dhs = dh_bands(deseam(X[i]), fut[i])[3]; dhc = dh_bands(deseam(fut[i]), fut[i])[3]
            per.append(np.r_[dh, dhs, dhc, H2 / max(H2.sum(), 1e-12), sh, pk, jump_ratio(X[i])])
        rowsA.append(dict(system=nm, arm=a, **dict(zip(["DH", "DH_deseam", "DH_ctl", *[f"frac{b}" for b in range(4)], *[f"shr{b}" for b in range(4)], "peak_mis", "jump"], np.nanmedian(np.array(per), 0)))))
A_ = pd.DataFrame(rowsA); gA = A_.groupby("arm").median(numeric_only=True)
print("===== P1-A: D_H by band (medians over systems; frac = share of the arm's D_H^2 in that band; shr = gen/true power share in the band) =====")
print(gA[["DH", "DH_deseam", "DH_ctl", "frac0", "frac1", "frac2", "frac3", "shr0", "shr1", "shr2", "shr3", "peak_mis", "jump"]].round(3).to_string())
print("truth jump ratio at the same positions (reference, should be ~1):", round(float(np.median([jump_ratio(S['fut'][i]) for S in R1.values() for i in range(len(S['fut']))])), 3), "| bands:", BN)
if "acal_ref" in gA.index:
    ga_ = gA.loc["acal_ref"]; ia = gA.loc["iaaft"] if "iaaft" in gA.index else None
    print("\nA1 broadband noise :", "SUPPORTED" if (ga_.frac3 >= 0.40 and ga_.shr3 >= 2) else "not supported", f"(B3 share of D_H^2 {ga_.frac3:.2f}, B3 power ratio {ga_.shr3:.2f}x)")
    print("A2 seams           :", "SUPPORTED" if (ga_.DH_deseam <= 0.8 * ga_.DH and ga_.DH_ctl <= 0.02) else "not supported", f"(D_H {ga_.DH:.3f} -> {ga_.DH_deseam:.3f} after smoothing seams; same operation on the truth: {ga_.DH_ctl:.3f})")
    print("A3 peak lost/drift :", "SUPPORTED" if (ga_.peak_mis >= 0.5 and ia is not None and ia.peak_mis <= 0.2) else "not supported", f"(peak mismatch rate acal {ga_.peak_mis:.2f} vs iaaft {ia.peak_mis if ia is not None else float('nan'):.2f})")
else: print("no acal_ref rollouts found: part A cannot be read for the corrector")
# ---------------- part B: MASE vs horizon, anchoring ----------------
HS = (1, 2, 5, 10, 20, 50, 128)
def mase_h(g, f, h): return float(np.mean(np.abs(g[:h] - f[:h]).mean(0) / (np.abs(np.diff(f, axis=0)).mean(0) + 1e-8)))
_f = _S["fut"][0]; assert abs(mase_h(_S["arms"]["iaaft"][0], _f, 10) - float(dmm.MASE(torch.tensor(_S["arms"]["iaaft"][0]), torch.tensor(_f), steps=10))) < 1e-4, "MASE != authors' MASE"
rowsB = []
for nm, S in R1.items():
    fut, ctx = S["fut"], S["ctx"]
    for a, X in S["arms"].items():
        vals = np.array([[mase_h(X[i], fut[i], h) for h in HS] + [float(np.mean(np.abs(X[i, 0] - ctx[i, -1]) / (np.abs(np.diff(fut[i], axis=0)).mean(0) + 1e-8)))] for i in range(len(fut))])
        rowsB.append(dict(system=nm, arm=a, **{f"h{h}": v for h, v in zip(HS, np.median(vals, 0))}, offset=np.median(vals, 0)[-1]))
B_ = pd.DataFrame(rowsB); gB = B_.groupby("arm").median(numeric_only=True)
print("\n===== P1-B: MASE_h (median over systems) and first-step offset |gen[0]-last context|/mean|one-step change| =====")
print(gB.round(3).to_string())
print("truth's own first-step offset (reference):", round(float(np.median([np.mean(np.abs(S["fut"][i, 0] - S["ctx"][i, -1]) / (np.abs(np.diff(S["fut"][i], axis=0)).mean(0) + 1e-8)) for S in R1.values() for i in range(len(S["fut"]))])), 3))
cand = [a for a in ("panda", "dynamix", "parrot", "hold") if a in gB.index]
share = {h: float(np.mean([B_[(B_.system == s) & B_.arm.isin(cand)].set_index("arm")[f"h{h}"].idxmin() == "panda" for s in R1])) for h in HS}
print("share of systems where panda has the lowest MASE_h among", cand, ":", {h: round(v, 2) for h, v in share.items()})
if "panda" in gB.index and "hold" in gB.index and "dynamix" in gB.index:
    oth = np.median([gB.loc["dynamix", "offset"], gB.loc["parrot", "offset"]])
    b1 = gB.loc["panda", "offset"] >= 2 * oth and gB.loc["panda", "h1"] > gB.loc["hold", "h1"] and gB.loc["panda", "h20"] < gB.loc["hold", "h20"]
    b2 = share[20] >= 0.6 and share[50] >= 0.6 and max(share[h] for h in (1, 2, 5, 10)) < 0.6
    print("\nB1 anchoring offset :", "SUPPORTED" if b1 else "not supported", f"(panda offset {gB.loc['panda', 'offset']:.2f} vs dynamix/parrot median {oth:.2f}; MASE_1 panda {gB.loc['panda', 'h1']:.2f} vs hold {gB.loc['hold', 'h1']:.2f}; MASE_20 panda {gB.loc['panda', 'h20']:.2f} vs hold {gB.loc['hold', 'h20']:.2f})")
    print("B2 horizon too short:", "SUPPORTED" if b2 else "not supported", f"(panda-best shares h<=10: {[round(share[h], 2) for h in (1, 2, 5, 10)]}, h=20: {share[20]:.2f}, h=50: {share[50]:.2f})")
