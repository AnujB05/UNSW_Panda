# CELL 10 [G] -- READ-OUT.  Applies the pre-stated rules of the first cell to whatever has been computed (seed-averaged where several seeds exist); writes results_confirm12/c12_summary.txt.  Paste the printed output back.
LOG = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); LOG.append(s)
HM = max(CTX_LENS); H0 = min(CTX_LENS)
if "swd_med" not in globals(): swd_med = lambda nm, arm: np.nan
def vS(nm, base, kind, k):
    vals = [(swd_med(nm, f"{base}-s{s}_{kind}") if k == "SWD" else val(nm, f"{base}-s{s}_{kind}", k)) for s in SEEDS]; vals = [v for v in vals if np.isfinite(v)]
    return float(np.mean(vals)) if vals else np.nan
def have(base, kind, nm): return np.isfinite(vS(nm, base, kind, "D_stsp"))
def boot_ci(d, B=4000):
    rng = np.random.default_rng(0); return tuple(np.percentile([np.median(rng.choice(d, len(d))) for _ in range(B)], [2.5, 97.5]))
def read(a, b, kind_a, kind_b, k, nms, thr=-0.5):
    """b minus a on metric k over systems where both exist.  Rule (pre-stated): median diff <= thr nat AND b lower on >= 70% of systems AND n >= 3."""
    d = np.array([vS(n, b, kind_b, k) - vS(n, a, kind_a, k) for n in nms]); d = d[np.isfinite(d)]
    if len(d) == 0: return dict(n=0, wins=0, med=np.nan, ci=(np.nan, np.nan), ok=None)
    return dict(n=len(d), wins=int((d < 0).sum()), med=float(np.median(d)), ci=boot_ci(d), ok=(len(d) >= 3 and np.median(d) <= thr and (d < 0).sum() >= 0.7 * len(d)))
def show(lab, r, k="D_stsp"):
    if r["n"] == 0: P(f"  {lab:58s} no data"); return
    flag = "" if r["n"] >= 3 else "  [n < 3: not readable]"
    P(f"  {lab:58s} {k:7s}: b lower on {r['wins']}/{r['n']}, median diff {r['med']:+.3f} CI [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}] -> {'RULE MET' if r['ok'] else 'not met'}{flag}")
ALLD = list(names); D3 = [n for n in names if R1[n]["D"] == 3]
INF = {fk: [n for n in names if n in FAM[fk]["dev_in"]] for fk in FAMS}; OUTF = {fk: [n for n in names if n not in FAM[fk]["dev_in"]] for fk in FAMS}
MK = ["D_stsp", "D_H", "kl_rg", "cd_err", "SWD"]
P("=" * 20, "confirm12 read-out | seeds", SEEDS, "| steps", STEPS, "| ctx lens", CTX_LENS, "| dev systems", len(names), "| families", {fk: (len(FAM[fk]['train']), len(INF[fk])) for fk in FAMS}, "(pretrain systems, in-family dev systems)", "=" * 20)
P("\nReminder: seed spread (earlier runs) D_stsp 0.21, D_H 0.024, kl 0.42; the rule threshold is 0.5 nat (about 2.4x the D_stsp seed spread).  n per family is small: read effect sizes and the per-system tables, not p-values.")
# ------------------------------------------------------------------------------------------------ R1 conditioning
P("\n===== R1 (conditioning): pooled, channel-independent: history", HM, "vs", H0, "samples, generator regime (flatcal), all dev systems =====")
for k in MK: show(f"pooled-ci: h{HM} vs h{H0}", read("pooled-h%d-ci" % H0, "pooled-h%d-ci" % HM, "flatcal", "flatcal", k, ALLD), k)
r1 = read("pooled-h%d-ci" % H0, "pooled-h%d-ci" % HM, "flatcal", "flatcal", "D_stsp", ALLD)
P(f"R1 -> conditioning on the full context {'IMPROVES' if r1['ok'] else 'does NOT clearly improve'} the generator's state-space fidelity as pre-stated (>= 0.5 nat, >= 70% of systems)")
if "DSM" in globals():
    P("history use (relative denoising-loss drop from seeing the history; cell 7):", DSM.set_index("model").history_gain.round(3).to_dict())
# ------------------------------------------------------------------------------------------------ R2 training distribution, R3 random-group control, R4 cross-family
for fk in FAMS:
    rk = RANDS[fk]
    P(f"\n===== R2 (training distribution) {fk} vs pooled, in-family dev systems {INF[fk]} =====")
    for h in CTX_LENS:
        for k in MK: show(f"h{h}: {fk} vs pooled", read(f"pooled-h{h}-ci", f"{fk}-h{h}-ci", "flatcal", "flatcal", k, INF[fk]), k)
    P(f"\n===== R3 (is the family label better than a random group of the same size?) {fk} vs {rk}, in-family dev systems =====")
    for h in CTX_LENS:
        for k in ("D_stsp", "D_H", "kl_rg"): show(f"h{h}: {fk} vs {rk}", read(f"{rk}-h{h}-ci", f"{fk}-h{h}-ci", "flatcal", "flatcal", k, INF[fk]), k)
    P(f"\n===== R4 (does transfer FAIL outside the family?) {fk} vs pooled on the {len(OUTF[fk])} OUT-of-family dev systems (b = {fk}; a POSITIVE diff means the family model is worse there) =====")
    for h in CTX_LENS:
        d = [vS(n, f"{fk}-h{h}-ci", "flatcal", "D_stsp") - vS(n, f"pooled-h{h}-ci", "flatcal", "D_stsp") for n in OUTF[fk]]; d = np.array([x for x in d if np.isfinite(x)])
        if len(d): P(f"  h{h}: {fk} minus pooled on out-of-family systems: median {np.median(d):+.2f} nat, family model worse on {int((d > 0).sum())}/{len(d)} -> " + ("TRANSFER FAILS OUTSIDE (family is specific)" if (len(d) >= 3 and np.median(d) >= 0.5 and (d > 0).sum() >= 0.7 * len(d)) else "no clear failure outside the family"))
    r2 = read(f"pooled-h{HM}-ci", f"{fk}-h{HM}-ci", "flatcal", "flatcal", "D_stsp", INF[fk]); r3 = read(f"{rk}-h{HM}-ci", f"{fk}-h{HM}-ci", "flatcal", "flatcal", "D_stsp", INF[fk])
    P(f"R2/R3 -> specialising on {fk} at h{HM}: vs pooled {'RULE MET' if r2['ok'] else 'not met'}; vs a random group of equal size {'RULE MET' if r3['ok'] else 'not met'}  (a family claim needs BOTH)")
# ------------------------------------------------------------------------------------------------ R5 channels
P("\n===== R5 (cross-channel conditioning): mv (one D=3 model) vs ci (per-channel), history", HM, ", D=3 dev systems", D3, "=====")
for t in ["pooled"] + FAMS:
    nl = D3 if t == "pooled" else [n for n in D3 if n in INF[t]]
    for k in ("D_stsp", "D_H", "kl_rg", "cd_err", "SWD"): show(f"{t}: mv vs ci", read(f"{t}-h{HM}-ci", f"{t}-h{HM}-mv", "flatcal", "flatcal", k, nl), k)
# ------------------------------------------------------------------------------------------------ R6 bar vs h4_iaaft
P("\n===== R6 (the bar): an arm clears it if it is lower than h4_iaaft on D_stsp, D_H, kl_rg AND cd_err on >= 70% of its systems with copy >= 0.5 =====")
def clears(base, kind, nms):
    ok = []
    for n in nms:
        if not have(base, kind, n): continue
        ok.append(all(vS(n, base, kind, k) < val(n, "h4_iaaft", k) for k in ("D_stsp", "D_H", "kl_rg", "cd_err")) and vS(n, base, kind, "copy") >= 0.5)
    return sum(ok), len(ok)
BASES = [base_of(t, h, c) for (t, h, c) in ZOO]; cleared = []
def scope_of(base):
    t, c = base.split("-")[0], base.split("-")[-1]; fk = t if t in FAM else next((f for f in FAMS if RANDS[f] == t), None); nl = D3 if c == "mv" else ALLD
    return nl if t == "pooled" else [n for n in nl if n in INF[fk]]
for base in BASES:
    for kind in ("flatcal", "h4cor"):
        a, b = clears(base, kind, scope_of(base))
        if b:
            hit = a >= 0.7 * b and b >= 3; P(f"  {base:22s} {kind:8s}: beats h4_iaaft on all four on {a}/{b} systems" + ("  <-- CLEARS" if hit else ""))
            if hit: cleared.append((base, kind))
P("R6 ->", "arms that clear the bar: " + str(cleared) if cleared else "NO arm clears the bar (as pre-stated: none expected)")
# ------------------------------------------------------------------------------------------------ R7 pointwise column
P("\n===== R7 (pointwise, chunk 1 only, cached Panda chunk): median MSE ratio vs raw Panda over systems (and the fraction of systems with ratio <= 1.05); tw01/ode01 = gentle refinement at sigma0 0.1; meanread = mean of", NS_MEAN, "generator samples =====")
def pw_ratio(base, nm, m, h, ref="panda"):
    rs = []
    for s in SEEDS:
        f = os.path.join(OUT, "pw1", f"{base}-s{s}__{nm}.pkl")
        if os.path.exists(f): d = pickle.load(open(f, "rb")); rs.append(float(np.median(d[m][h]) / (np.median(d[ref][h]) + 1e-12)))
    return float(np.mean(rs)) if rs else np.nan
rows = []
for base in BASES:
    for m in ("tw01", "ode01", "meanread"):
        for ref in (("panda", "hold") if m == "meanread" else ("panda",)):
            r = {h: [pw_ratio(base, n, m, h, ref) for n in names] for h in PW_H}
            if all(np.all(~np.isfinite(v)) for v in r.values()): continue
            rows.append(dict(model=base, method=m, vs=ref, **{f"med@{h}": float(np.nanmedian(r[h])) for h in PW_H}, frac_le_1_05_min=float(min(np.nanmean(np.array(r[h])[np.isfinite(r[h])] <= 1.05) for h in PW_H)), n=int(np.isfinite(r[PW_H[-1]]).sum())))
PWT = pd.DataFrame(rows)
if len(PWT):
    P(PWT.round(3).to_string(index=False)); PWT.to_csv(os.path.join(OUT, "R7_pointwise.csv"), index=False)
    g = PWT[(PWT.vs == "panda") & (PWT.method != "meanread")]; P("\nR7 do-no-harm check (gentle refinement, >= 70% of systems with ratio <= 1.05 at EVERY h): " + ("; ".join(f"{r.model}/{r.method}: {'PASS' if r.frac_le_1_05_min >= 0.7 else 'fail'}" for r in g.itertuples()) if len(g) else "n/a"))
    gm = PWT[(PWT.vs == "panda") & (PWT.method == "meanread")]; P("R7 mean read-out vs Panda at h=128 (a ratio < 1 would be a pointwise GAIN from a generator's mean):", {row["model"]: round(float(row["med@128"]), 3) for _, row in gm.iterrows()})
# ------------------------------------------------------------------------------------------------ R8 purpose-trained NVAR
P("\n===== R8 (reviewer's objection): purpose-trained NVAR on the same data vs the best model arm (D_stsp) =====")
def best_model_arm(nms, kind="flatcal"):
    cand = [(np.nanmedian([vS(n, b, kind, "D_stsp") for n in nms]), b) for b in BASES if all(have(b, kind, n) for n in nms)]
    return min(cand) if cand else (np.nan, None)
for fk in FAMS:
    nms = [n for n in INF[fk] if R1[n]["D"] == 3]; bm, bb = best_model_arm(nms)
    for arm in (f"nvar-{fk}", "nvar-pooled", "nvar-sys", "nvar_noisy"):
        d = np.array([val(n, arm, "D_stsp") - vS(n, bb, "flatcal", "D_stsp") for n in nms if bb]); d = d[np.isfinite(d)]
        if len(d): P(f"  in-family systems of {fk}: {arm:12s} minus best model arm [{bb}, median D_stsp {bm:.2f}]: median {np.median(d):+.2f} nat; NVAR lower on {int((d < 0).sum())}/{len(d)}" + ("   <-- the classical model fitted on the same data wins: drop the 'corrector' framing for this line" if (len(d) >= 3 and (d < 0).sum() >= 0.7 * len(d) and arm != "nvar-sys") else ""))
# ------------------------------------------------------------------------------------------------ summary tables
P("\n===== medians over systems (seed-averaged model arms; lower is better except copy ~ not 1) =====")
def tbl(nms, title):
    spec = [("panda", lambda n, k: val(n, "panda", k)), ("iaaft (multichannel)", lambda n, k: val(n, "iaaft", k)), ("h4_iaaft (the bar)", lambda n, k: val(n, "h4_iaaft", k) if k != "SWD" else swd_med(n, "h4_iaaft")),
            ("h4_iaaft, independent channels", lambda n, k: val(n, "h4_iaaftI", k) if k != "SWD" else swd_med(n, "h4_iaaftI")), ("floor (real trajectory)", lambda n, k: val(n, "ctl_floorA", k) if k != "SWD" else swd_med(n, "ctl_floorA"))]
    spec += [(a, (lambda a: lambda n, k: val(n, a, k) if k != "SWD" else swd_med(n, a))(a)) for a in ("nvar-pooled", "nvar-sys") + tuple(f"nvar-{fk}" for fk in FAMS)]
    for base in BASES:
        for kind in ("flatcal", "h4cor"): spec.append((f"{base}_{kind}", (lambda b, kd: lambda n, k: vS(n, b, kd, k))(base, kind)))
    rows = {}
    for lab, f in spec:
        v = {k: np.nanmedian([f(n, k) for n in nms]) if any(np.isfinite(f(n, k)) for n in nms) else np.nan for k in MK + ["copy", "nrmse128"]}
        n_ok = sum(np.isfinite(f(n, "D_stsp")) for n in nms)
        if n_ok: rows[lab] = dict(n=n_ok, **v)
    P(f"-- {title} ({len(nms)} systems)"); P(pd.DataFrame(rows).T.round(3).to_string())
for fk in FAMS: tbl(INF[fk], f"in-family dev systems of {fk}")
tbl(ALLD, "all dev systems (family models only partly present)")
open(os.path.join(OUT, "c12_summary.txt"), "w").write("\n".join(LOG)); 
try: pickle.dump(SWD, open(os.path.join(OUT, "swd.pkl"), "wb"))
except Exception: pass
print("\nwritten:", os.path.join(OUT, "c12_summary.txt"))
