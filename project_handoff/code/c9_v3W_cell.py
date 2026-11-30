# ======================= CELL V3W (A: amplitude audit of dc, no model, ~3-6 min | B: does system diversity change what the corrector learns? trains 3 small-budget correctors; resumable) =======================
# Select parts with  V3W_RUN = ("A", "B")  (default both) before running.  Needs notebook globals: cor, dev, DEV_OUT, reg, ROOT, bank (B), and optionally CK, BANK_STRATA.
# ---- PART A (no model): how much does dc depend on AMPLITUDE?  (V3V: within a system Spearman(dc, stdr) = +0.89; ridge alone had dc 3.82 at stdr 0.07; calibrated ridge 5.91 vs iaaft 5.67.)
#   A1 dose-response: take the REAL tail and IAAFT tail, rescale deviations from the series' own tail mean by a in (0.07, 0.2, 0.5, 0.8, 1, 1.25, 1.5, 2); dc_signed = median log(err(x)/err(real tail)).  Real data at a=1 is the floor.
#   A2 amplitude-matched dc: rescale each channel of a stored arm's tail to the real tail's std (about its own mean) and recompute dc; arms iaaft, v2_cl, acal_cl (stored rollouts; ridge/NVAR rollouts are not stored).
#   Pre-stated readings (dev10 clean systems):
#   (NOTE after the first run: the direction of W1 was mis-specified by me; on real data shrinking RAISES dc, see findings.)
#   W1  dc(real, a=0.2) <= dc(real, a=1) - 1 on >= 7/10 systems  -> dc is amplitude-sensitive even on REAL data (not scale invariant): every dc comparison needs stdr or matched dc.
#       |dc(a=0.2) - dc(a=1)| < 0.5 on >= 7/10                    -> amplitude is NOT what drives dc on real data; V3V's +0.89 came from shape (collapse changes the series, not just its scale).
#   W2  median (v2_cl - iaaft) gap changes by > 0.5 between raw and matched dc -> earlier corrector-vs-iaaft dc conclusions depend on amplitude; else robust (these arms have stdr about 1, so robust is expected).
#   Also prints the NVAR (V3O) rows' stdr keys if the cache has them; otherwise says they are not stored.
# ---- PART B (trains): system diversity.  Train correctors of identical recipe and budget (STEPS, default 4000 < the 12000 of the pretrained one) on NESTED random subsets of the 51 pretraining systems (12, 25, all), then score on the SAME dev windows (never seen):
#   R2 = 1 - SSE/SS of the denoised chunk coefficients, per DCT band, at sigma in (0.3, 1, 3, 12), same noise draws for every model (comparable across models, unlike the EDM loss, which depends on each model's own pooled std).  sigma 12 = the generation regime (history is the only information).
#   Pre-stated readings (medians over the 53 dev systems; gains = all-systems model minus 12-systems model):
#   D1  gain >= 0.05 in R2 at (sigma 0.3, band 32-63) or (sigma 1, band 16-31), monotone over 12 < 25 < all  -> denoising generalisation improves with diversity.
#   D2  gain >= 0.03 in R2 at (sigma 12, band 4-15) or (sigma 12, band 1-3), monotone                      -> history use improves with diversity (the thing V3S found missing).
#   D3  all gains < 0.02                                                                                  -> diversity is not the lever at this scale / budget (or 51 systems is already too few to see a slope).
#   Confounds stated up front: ONE random nested subset draw (which systems are included matters), ONE seed, a shorter budget than the pretrained model, subsets change both diversity and data per step coverage; a flat result does not prove diversity cannot matter at Panda's scale (about 20k systems, not re-verified).
import os, glob, pickle, numpy as np, pandas as pd, torch, corrlib as cl, confirm9 as c9, confirm7 as c7
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); LL = c9.L; HH = c9.H; RUN = globals().get("V3W_RUN", ("A", "B")); TL = c7.TAIL
# ========================================================================= PART A
def dcs(os_, x, ref):
    return float(np.median([np.log(os_.err(x[i]) / (os_.err(ref[i]) + 1e-12) + 1e-12) for i in range(len(ref))]))
def rescale(x, a):
    m = x.mean(1, keepdims=True); return m + a * (x - m)
def match_std(x, ref):
    m = x.mean(1, keepdims=True); mr = ref.mean(1, keepdims=True); sx = x.std(1, keepdims=True) + 1e-9; sr = ref.std(1, keepdims=True)
    return mr + (x - m) * sr / sx
if "A" in RUN:
    AS = (0.07, 0.2, 0.5, 0.8, 1.0, 1.25, 1.5, 2.0); rowsA = []
    for r in dev:
        if not os.path.exists(os.path.join(DEV_OUT, f"roll_acal_{r['name']}.npy")): continue
        test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); os_ = c7.OneStep(judge); real = fut[:, -TL:]; arms = {"iaaft": c7.iaaft_ctx_rollout(ctx, c9.K * c9.L)[:, -TL:]}
        for nm in ("v2", "acal"): arms[nm + "_cl"] = np.load(os.path.join(DEV_OUT, f"roll_{nm}_{r['name']}.npy"))[:, -TL:]
        row = dict(system=r["name"])
        for a in AS: row[f"real@{a:g}"] = dcs(os_, rescale(real, a), real); row[f"iaaft@{a:g}"] = dcs(os_, rescale(arms["iaaft"], a), real)
        for nm, x in arms.items(): row[f"{nm}:raw"] = dcs(os_, x, real); row[f"{nm}:matched"] = dcs(os_, match_std(x, real), real); row[f"{nm}:stdr"] = float(np.median([np.mean(x[i].std(0) / (real[i].std(0) + 1e-9)) for i in range(len(real))]))
        rowsA.append(row); print("A", r["name"], {k: round(row[k], 2) for k in ("real@0.2", "real@1", "iaaft:raw", "iaaft:matched", "v2_cl:raw", "v2_cl:matched")}, flush=True)
    dA = pd.DataFrame(rowsA); n = len(dA)
    print(f"\n===== V3W part A (n={n} dev systems; dc_signed = log(err(x)/err(real tail)); medians over systems) =====")
    print("dose-response (rows: scale a of the deviations from the tail mean; columns: REAL tail, IAAFT tail):"); print(pd.DataFrame({"real": {a: dA[f"real@{a:g}"].median() for a in AS}, "iaaft": {a: dA[f"iaaft@{a:g}"].median() for a in AS}}).round(2).to_string())
    print("\nraw vs amplitude-matched dc and stdr:"); print(pd.DataFrame({nm: {"raw": dA[f"{nm}:raw"].median(), "matched": dA[f"{nm}:matched"].median(), "stdr": dA[f"{nm}:stdr"].median()} for nm in ("iaaft", "v2_cl", "acal_cl")}).T.round(2).to_string())
    c1 = int((dA["real@0.2"] <= dA["real@1"] - 1).sum()); c2 = int(((dA["real@0.2"] - dA["real@1"]).abs() < 0.5).sum())
    gap_raw = float((dA["v2_cl:raw"] - dA["iaaft:raw"]).median()); gap_m = float((dA["v2_cl:matched"] - dA["iaaft:matched"]).median())
    print(f"\nW1: real tail at a=0.2 is >=1 nat below a=1 on {c1}/{n} (needs >=7 for 'dc amplitude-sensitive'); |diff| < 0.5 on {c2}/{n} (needs >=7 for 'amplitude not the driver') ->", "AMPLITUDE-SENSITIVE" if c1 >= 7 else ("NOT AMPLITUDE" if c2 >= 7 else "mixed"))
    print(f"W2: median (v2_cl - iaaft) dc gap raw {gap_raw:+.2f} vs matched {gap_m:+.2f} (change {gap_m - gap_raw:+.2f}; > 0.5 -> earlier conclusions depend on amplitude)")
    nv = glob.glob(os.path.join(DEV_OUT, "nvar2_*.pkl"))
    if nv:
        ks = [k for k in pickle.load(open(nv[0], "rb")) if "std" in k.lower()]; print("NVAR (V3O) cached rows contain amplitude keys:", ks if ks else "none (stdr of NVAR was never stored; rerun V3O with stdr to check its dc gain)")
# ========================================================================= PART B
if "B" in RUN:
    CKD = globals().get("CK", "ck9"); os.makedirs(CKD, exist_ok=True); STEPS = int(globals().get("V3W_STEPS", 4000)); SIZES = globals().get("V3W_SIZES", (12, 25, None)); BS = globals().get("BANK_STRATA", ("chaotic",))
    ids = []
    for rr in reg:
        if rr["split"] != "pretrain" or rr["stratum"] not in BS or rr["stratum"] == "real": continue
        k = 12 if rr["level"] == 3 else 6; ids += [rr["name"]] * (k * int(rr["D"]))
    if len(ids) != bank.shape[0]: raise RuntimeError(f"bank rows {bank.shape[0]} != reconstructed {len(ids)}: system ids cannot be aligned (check BANK_STRATA / traj_per_level); part B stopped, nothing trained")
    ids = np.array(ids); systems = sorted(set(ids)); order = list(np.random.default_rng(0).permutation(systems)); sizes = []
    for s in SIZES:
        s = len(systems) if s is None else min(int(s), len(systems))
        if s not in sizes: sizes.append(s)
    print(f"B: {len(systems)} pretraining systems, bank {bank.shape}; sizes {sizes}; steps {STEPS} each (checkpoints in {CKD}/div_*.pt)", flush=True); models = {}
    for s in sizes:
        mask = np.isin(ids, order[:s]); 
        with torch.enable_grad():          # an earlier cell (V3R) set torch.set_grad_enabled(False) globally; training needs gradients
            models[f"sys{s}"] = c9.train_pretrain_corrector(bank[mask], STEPS, ck_path=os.path.join(CKD, f"div_{s}_{STEPS}.pt"), seed=0)
    models["pre12000"] = cor
    SIG = (0.3, 1.0, 3.0, 12.0); BANDS = [("0", 0, 1), ("1-3", 1, 4), ("4-15", 4, 16), ("16-31", 16, 32), ("32-63", 32, 64)]; torch.set_grad_enabled(False); NW = 1024; res = {m: [] for m in models}; names = []
    for r in dev:
        try:
            test, _ = c9.load_arrays(r); arr = np.ascontiguousarray(test.transpose(0, 2, 1).reshape(-1, test.shape[1], 1)).astype(np.float32); W = cl.Windows(arr, LL, HH, 128, 6)
        except Exception as e: print("skip", r["name"], repr(e)[:80]); continue
        b = W.sample(NW, np.random.default_rng(0)); h = torch.from_numpy(b["hist"]); hl = h[:, -1, :]; x0 = torch.from_numpy(b["chunk"]) - hl[:, None, :]; hrel = h - hl[:, None, :]; g = torch.Generator().manual_seed(1)
        eps = {s: torch.randn(NW, 1, LL, generator=g) for s in SIG}; names.append(r["name"])
        for m, mod in models.items():
            net = mod.ema; c0 = net.to_coef(x0); out = {}
            for s in SIG:
                den, _ = net.denoise_coef(c0 + s * eps[s], torch.full((NW,), float(s)), hrel, hl, torch.ones(NW), None)
                out[s] = {bn: 1.0 - float(((den[:, 0, a:z] - c0[:, 0, a:z]) ** 2).sum() / ((c0[:, 0, a:z] ** 2).sum() + 1e-12)) for bn, a, z in BANDS}
            res[m].append(out)
        print("B", r["name"], {m: round(res[m][-1][12.0]["4-15"], 3) for m in models}, flush=True)
    print(f"\n===== V3W part B (median R2 over {len(names)} dev systems; rows model, columns band; same windows and noise for every model) =====")
    for s in SIG:
        print(f"\n--- sigma {s:g} ---"); print(pd.DataFrame({m: {bn: float(np.median([o[s][bn] for o in res[m]])) for bn, _, _ in BANDS} for m in models}).T.round(3).to_string())
    lo, hi = f"sys{sizes[0]}", f"sys{sizes[-1]}"; mid = [f"sys{s}" for s in sizes[1:-1]]; med = lambda m, s, bn: float(np.median([o[s][bn] for o in res[m]]))
    mono = lambda s, bn: all(med(a, s, bn) <= med(b_, s, bn) + 1e-9 for a, b_ in zip([lo] + mid, mid + [hi]))
    d1 = max(med(hi, 0.3, "32-63") - med(lo, 0.3, "32-63"), med(hi, 1.0, "16-31") - med(lo, 1.0, "16-31")); d2 = max(med(hi, 12.0, "4-15") - med(lo, 12.0, "4-15"), med(hi, 12.0, "1-3") - med(lo, 12.0, "1-3"))
    m1 = mono(0.3, "32-63") or mono(1.0, "16-31"); m2 = mono(12.0, "4-15") or mono(12.0, "1-3")
    print(f"\nD1 denoising generalisation: gain {d1:+.3f} (needs >=0.05), monotone {m1} | D2 history use (sigma 12): gain {d2:+.3f} (needs >=0.03), monotone {m2} | all gains < 0.02: {max(d1, d2) < 0.02}")
    print("VERDICT B:", "D1" if d1 >= 0.05 and m1 else "", "D2" if d2 >= 0.03 and m2 else "", "D3 (diversity not the lever here)" if max(d1, d2) < 0.02 else "", "(see tables if none printed: between thresholds)")
    print("reminder: one nested subset draw, one seed, shorter budget than pre12000; pre12000 is shown only as a reference (more steps, not comparable).")
