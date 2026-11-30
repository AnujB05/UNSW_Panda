# ======================= CELL V3T (pooled NONLINEAR predictors vs history length: is the obstacle the 32-sample window or pooling itself?  ~5-12 min total; trains 3 small MLPs on the bank) =======================
# Why: V3S showed that a pooled ridge predicts the chunk's low DCT bands from the 32-sample history with R2 ~ 0 on unseen systems, while per-system / in-context fits reach 0.2-0.9, and the net at sigma 12 sits at ~0.03.
# That leaves two explanations (and a third): (1) the 32-sample window is too short for a POOLED model to identify the system (longer history would fix it, as for Panda which sees 512 samples);
# (2) pooling itself is the obstacle (the history -> future map is system specific; only a per-series fit helps); (3) the pooled ridge is simply too weak and a nonlinear pooled model does better even at 32 samples.
# Models (all trained on the pretraining bank windows only; input = last Hn samples relative to the last one + the last value, Hn in {32, 128, 512}; target = first 64 DCT coefficients of (chunk - last value) / pooled std; MLP 3 x 512 GELU, 4000 steps, AdamW lr 1e-3 cosine):
#   mlp32 / mlp128 / mlp512 ; plus references on the SAME test windows: pool_lin32 (pooled ridge), ctx_lin32 (per-series ridge in the 512 context), sys_quad32 (per-system ridge on judge trajectories).
# Test windows: dev systems, 3 starts x up to 8 series x 5 chunks, exactly as V3S.  R2 = 1 - SSE/SS per band, medians over systems; also split by 'predictable' (sys_quad32 R2 in band 4-15 > 0.5) vs the rest, and printed on held-out windows of the BANK (same systems) to separate fitting from generalisation.
# Pre-stated reading (bands 1-3 and 4-15, medians over all dev systems unless stated):
#   T1  mlp512 - mlp32 > 0.15                               -> a pooled model with long history identifies the system; the 32-sample window is the bottleneck (supports a long-context corrector).
#   T2  mlp32 ~ pool_lin32 (|diff| < 0.05) AND mlp512 ~ mlp32 (< 0.05) -> pooling itself is the obstacle; longer history does not help a pooled net; the route is in-context fitting (test-time fine-tune, NVAR, ridge base).
#   T3  mlp512 >= 0.7 x sys_quad32 on the predictable group -> a pooled long-context net approaches the system-known ceiling (Panda-like behaviour is available to the corrector).
#   T4  mlp32 - pool_lin32 > 0.10                            -> nonlinearity extracts system identity from 32 samples partially (so the pooled ridge in V3S was too weak a reference).
#   Overfit guard: if bank-heldout R2 exceeds dev R2 by > 0.3 in a band for mlp512, the long-history net memorises the training systems (then T1 may be reading fitting, not identification).
import zlib, numpy as np, pandas as pd, torch, torch.nn as nn, corrlib as cl, confirm9 as c9
LL = c9.L; HH = c9.H; CT = 512; HS = (32, 128, 512); STEPS = 4000
BANDS = [("0", 0, 1), ("1-3", 1, 4), ("4-15", 4, 16), ("16-31", 16, 32), ("32-63", 32, 64)]
DM = cl._dct_matrix(LL)[:64].astype(np.float64)
def bank_set(arr, Hn, n, rng):
    b = cl.Windows(arr, LL, Hn, 128, 6).sample(n, rng); h = b["hist"][:, :, 0].astype(np.float64); hl = h[:, -1]
    return np.concatenate([h - hl[:, None], hl[:, None]], 1), (b["chunk"][:, :, 0].astype(np.float64) - hl[:, None]) @ DM.T
def feats_q(X32):
    iu = np.triu_indices(X32.shape[1]); return np.concatenate([X32, (X32[:, :, None] * X32[:, None, :])[:, iu[0], iu[1]]], 1)
def ridge_fit(X, Y, lam):
    mu, sd = X.mean(0), X.std(0) + 1e-8; Z = (X - mu) / sd; ym = Y.mean(0)
    W = np.linalg.solve(Z.T @ Z + lam * len(Z) * np.eye(Z.shape[1]), Z.T @ (Y - ym)); return lambda Xn: ((Xn - mu) / sd) @ W + ym
def train_mlp(X, Y, seed=0):
    torch.manual_seed(seed); xs = float(X.std()); ys = Y.std(0) + 1e-8; Xt = torch.from_numpy(X / xs).float(); Yt = torch.from_numpy(Y / ys).float()
    net = nn.Sequential(nn.Linear(X.shape[1], 512), nn.GELU(), nn.Linear(512, 512), nn.GELU(), nn.Linear(512, 512), nn.GELU(), nn.Linear(512, 64))
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, STEPS); g = torch.Generator().manual_seed(seed)
    with torch.enable_grad():
        for it in range(STEPS):
            i = torch.randint(0, len(Xt), (512,), generator=g); loss = ((net(Xt[i]) - Yt[i]) ** 2).mean(); opt.zero_grad(); loss.backward(); opt.step(); sch.step()
    net.eval(); return lambda Xn: net(torch.from_numpy(Xn / xs).float()).detach().numpy().astype(np.float64) * ys
rng = np.random.default_rng(0); print("training pooled models on the bank ...", flush=True)
MLP, HELD = {}, {}
for Hn in HS:
    X, Y = bank_set(bank, Hn, 60000, rng); MLP[Hn] = train_mlp(X, Y); Xh, Yh = bank_set(bank, Hn, 4000, np.random.default_rng(99)); HELD[Hn] = (Xh, Yh); print("  mlp", Hn, "trained", flush=True)
X32, Y32 = bank_set(bank, 32, 30000, rng); LIN32 = ridge_fit(X32, Y32, 1e-2)
def band_acc(P, Y, acc):
    for b, a, z in BANDS: acc[b][0] += float(((P[:, a:z] - Y[:, a:z]) ** 2).sum()); acc[b][1] += float((Y[:, a:z] ** 2).sum())
fin = lambda acc: {b: 1.0 - v[0] / (v[1] + 1e-12) for b, v in acc.items()}
HELDR2 = {Hn: fin((lambda a: (band_acc(MLP[Hn](HELD[Hn][0]), HELD[Hn][1], a), a)[1])({b: [0.0, 0.0] for b, _, _ in BANDS})) for Hn in HS}
def win(z, starts, Hn):
    h = np.stack([z[s - Hn:s] for s in starts]); hl = h[:, -1]; ch = np.stack([z[s:s + LL] for s in starts]); return np.concatenate([h - hl[:, None], hl[:, None]], 1), (ch - hl[:, None]) @ DM.T
def one_system(r):
    test, judge = c9.load_arrays(r); D = test.shape[-1]; rs = np.random.default_rng(zlib.crc32(r["name"].encode()))
    names = [f"mlp{h}" for h in HS] + ["pool_lin32", "ctx_lin32", "sys_quad32"]; acc = {m: {b: [0.0, 0.0] for b, _, _ in BANDS} for m in names}
    series = [(i, c) for i in range(test.shape[0]) for c in range(D)]; rs.shuffle(series); series = series[:8]
    jarr = np.ascontiguousarray(judge.transpose(0, 2, 1).reshape(-1, judge.shape[1], 1)).astype(np.float32); Xj, Yj = bank_set(jarr, 32, 20000, rs); SYS = ridge_fit(feats_q(Xj), Yj, 1e-2)
    for (i, c) in series:
        x = test[i, :, c].astype(np.float64); T = len(x)
        for _ in range(3):
            s0 = int(rs.integers(0, T - (CT + 5 * LL))); mu, sd = x[s0:s0 + CT].mean(), x[s0:s0 + CT].std()
            if sd < 1e-6: continue
            z = (x - mu) / sd; te = [s0 + CT + k * LL for k in range(5)]; W = {Hn: win(z, te, Hn) for Hn in HS}; X32t, Yt = W[32]
            tr = list(range(s0 + 32, s0 + CT - LL + 1, 2)); Xtr, Ytr = win(z, tr, 32); cut = int(0.75 * len(tr)); best = None
            for lam in (1e-3, 1e-2, 1e-1):
                f = ridge_fit(Xtr[:cut], Ytr[:cut], lam); e = float(((f(Xtr[cut:]) - Ytr[cut:]) ** 2).mean()); best = (e, lam) if best is None or e < best[0] else best
            P = {f"mlp{h}": MLP[h](W[h][0]) for h in HS}; P["pool_lin32"] = LIN32(X32t); P["ctx_lin32"] = ridge_fit(Xtr, Ytr, best[1])(X32t); P["sys_quad32"] = SYS(feats_q(X32t))
            for m, Pm in P.items(): band_acc(Pm, Yt, acc[m])
    return {m: fin(a) for m, a in acc.items()}
rows, names = [], []
for r in dev:
    try:
        res = one_system(r); rows.append(res); names.append(r["name"]); print("T", r["name"], {m: round(res[m]["4-15"], 2) for m in ("mlp32", "mlp512", "ctx_lin32", "sys_quad32")}, flush=True)
    except Exception as e: print("skip", r["name"], repr(e)[:100])
M = [f"mlp{h}" for h in HS] + ["pool_lin32", "ctx_lin32", "sys_quad32"]; pred = np.array([r_["sys_quad32"]["4-15"] > 0.5 for r_ in rows])
def table(idx, title):
    sub = [rows[i] for i in range(len(rows)) if idx[i]]
    if not sub: return
    print(f"\n--- {title} (n={len(sub)}): R2 by DCT band of the chunk, medians over systems ---"); print(pd.DataFrame({b: {m: float(np.median([r_[m][b] for r_ in sub])) for m in M} for b, _, _ in BANDS}).round(3).to_string())
table(np.ones(len(rows), bool), "ALL dev systems"); table(pred, "PREDICTABLE group (sys_quad32 R2 band 4-15 > 0.5)"); table(~pred, "REST")
print("\nbank-heldout R2 (same systems, new windows) per band:"); print(pd.DataFrame({f"mlp{h}": HELDR2[h] for h in HS}).T.round(3).to_string())
md = lambda m, b, idx=None: float(np.median([rows[i][m][b] for i in range(len(rows)) if (idx is None or idx[i])]))
for b in ("1-3", "4-15"):
    print(f"band {b:5s}: T1 mlp512-mlp32 {md('mlp512', b) - md('mlp32', b):+.3f} (>0.15) | T2 mlp32-pool_lin32 {md('mlp32', b) - md('pool_lin32', b):+.3f} (|.|<0.05) | T4 same as T2 (>0.10)"
          f" | T3 (predictable group) mlp512 {md('mlp512', b, pred):.2f} vs 0.7 x sys_quad32 {0.7 * md('sys_quad32', b, pred):.2f}" if pred.any() else f"band {b}: no predictable group")
print("overfit guard (bank-heldout minus dev, mlp512):", {b: round(HELDR2[512][b] - md("mlp512", b), 3) for b in ("1-3", "4-15")}, "(> 0.3 -> memorisation)")
