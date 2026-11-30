# ======================= CELL V3S (is there predictive information in the 32-sample history, and does the net use it?  no network training; ~3-6 min total) =======================
# Why: V3R showed that at sigma = 12 (the generation regime) the network beats the pooled-prior baseline only in DCT coefficient 0 (skill 0.56); bands 1-15 ~0.01.  V3Q showed that real history does not help dc.
# Question: is the history uninformative about the chunk's low bands (nothing to use), or informative but unused (a conditioning/training fault), and does an IN-CONTEXT fit see more than a pooled one?
# Setup: dev systems (all 53 in `dev`), series = single channels.  For each series, draw start points s0 (3 per series, up to 8 series per system): context = x[s0:s0+512] (normalises), test windows = the 5 real chunks after it
# (history = the 32 real samples before each chunk; target = DCT of (chunk - last history value), coefficients 0..63).  EVERY predictor is scored on exactly the same test windows.
# R2(band) = 1 - sum squared error / sum squared target (targets have mean ~0 by construction of the anchor), medians over systems; negative = worse than predicting 0.
# Predictors (features = 32 history samples relative to the last, plus the last value; 'quad' adds all pairwise products):
#   pool_lin / pool_quad : ridge fitted on windows of the PRETRAINING bank (the network's own training data), applied to the dev windows
#   ctx_lin / ctx_quad   : ridge fitted per series on windows INSIDE its own 512-sample context (history 32 -> chunk 128), lambda chosen on the last quarter of those windows
#   sys_lin / sys_quad   : ridge fitted on the judge trajectories of the same system (a system-specific upper-ish reference; data the arms never see)
#   net_s12 / net_s3     : the EMA denoiser itself at sigma 12 / 3 (one noise draw per window, input = true chunk + noise).  net_s12 is (almost) a pure history prediction (the input is mostly noise) = the generation regime.
#                          net_s3 still contains the true chunk through the noisy input, so it is a DENOISING score, NOT comparable to the predictors; it is printed only as a reference.
# Pre-stated reading (bands 1-3 and 4-15, medians over dev systems; differences in R2):
#   P1  net_s12 within 0.05 of pool_quad                 -> the net extracts about what a pooled predictor can; the limit is the information in 32 pooled samples.
#   P2  pool_quad exceeds net_s12 by > 0.15              -> the net under-uses available history information (conditioning / training fault).
#   P3  ctx_quad (or ctx_lin) exceeds pool_quad by > 0.15 -> in-context identification adds real predictive information (supports test-time fitting / in-context dynamics).
#   P4  sys_quad ~ pool_quad (within 0.05) and ctx ~ pool   -> 32 samples carry little extra even with the system known: the history window is too short for these bands.
#   P5  every predictor < 0.10 in bands 1-15                -> no usable linear/quadratic information in 32 samples; extend the history (512-sample context) before anything else.
import zlib, numpy as np, pandas as pd, torch, corrlib as cl, confirm9 as c9
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); LL = c9.L; HH = c9.H; CT = 512
BANDS = [("0", 0, 1), ("1-3", 1, 4), ("4-15", 4, 16), ("16-31", 16, 32), ("32-63", 32, 64)]
DM = cl._dct_matrix(LL)[:64].astype(np.float64)           # rows: first 64 DCT basis vectors
def feats(hrel, hl, quad):
    X = np.concatenate([hrel, hl[:, None]], 1)
    if not quad: return X
    iu = np.triu_indices(X.shape[1]); return np.concatenate([X, (X[:, :, None] * X[:, None, :])[:, iu[0], iu[1]]], 1)
def ridge_fit(X, Y, lam):
    mu, sd = X.mean(0), X.std(0) + 1e-8; Z = (X - mu) / sd; ym = Y.mean(0)
    A = Z.T @ Z + lam * len(Z) * np.eye(Z.shape[1]); W = np.linalg.solve(A, Z.T @ (Y - ym)); return lambda Xn: ((Xn - mu) / sd) @ W + ym
def windows_from(z, starts, with_target=True):
    hist = np.stack([z[s - HH:s] for s in starts]); ch = np.stack([z[s:s + LL] for s in starts]); hl = hist[:, -1]
    return hist - hl[:, None], hl, (ch - hl[:, None]) @ DM.T
def bank_windows(arr, n, rng):
    W = cl.Windows(arr, LL, HH, 128, 6); b = W.sample(n, rng); h = b["hist"][:, :, 0].astype(np.float64); hl = h[:, -1]
    return h - hl[:, None], hl, (b["chunk"][:, :, 0].astype(np.float64) - hl[:, None]) @ DM.T
rng = np.random.default_rng(0)
LAMS = (1e-3, 1e-2, 1e-1)
print("fitting pooled ridge on the pretraining bank ...", flush=True)
hb, lb, yb = bank_windows(bank, 30000, rng); POOL = {q: ridge_fit(feats(hb, lb, q), yb, 1e-2) for q in (False, True)}
def band_r2(P, Y):
    return {b: 1.0 - float(((P[:, a:z] - Y[:, a:z]) ** 2).sum() / ((Y[:, a:z] ** 2).sum() + 1e-12)) for b, a, z in BANDS}
@torch.no_grad()
def net_pred(hrel, hl, Y, sigma, seed=0):
    g = torch.Generator().manual_seed(seed); n = len(Y); c0 = torch.zeros(n, 1, LL); c0[:, 0, :64] = torch.from_numpy(Y).float()      # only the first 64 coefficients are scored; the rest are not needed
    c0 = c0 + 0.0; cn = c0 + sigma * torch.randn(c0.shape, generator=g); sg = torch.full((n,), float(sigma))
    den, _ = cor.ema.denoise_coef(cn, sg, torch.from_numpy(hrel).float()[:, :, None], torch.from_numpy(hl).float()[:, None], torch.ones(n), None)
    return den[:, 0, :64].numpy().astype(np.float64)
def one_system(r):
    test, judge = c9.load_arrays(r); D = test.shape[-1]; rs = np.random.default_rng(zlib.crc32(r["name"].encode()))
    acc = {m: {b: [0.0, 0.0] for b, _, _ in BANDS} for m in ("pool_lin", "pool_quad", "ctx_lin", "ctx_quad", "sys_lin", "sys_quad", "net_s12", "net_s3")}
    series = [(i, c) for i in range(test.shape[0]) for c in range(D)]; rs.shuffle(series); series = series[:8]
    jarr = np.ascontiguousarray(judge.transpose(0, 2, 1).reshape(-1, judge.shape[1], 1)).astype(np.float32); hj, lj, yj = bank_windows(jarr, 20000, rs)
    SYS = {q: ridge_fit(feats(hj, lj, q), yj, 1e-2) for q in (False, True)}
    for (i, c) in series:
        x = test[i, :, c].astype(np.float64); T = len(x)
        for _ in range(3):
            s0 = int(rs.integers(0, T - (CT + 5 * LL))); mu, sd = x[s0:s0 + CT].mean(), x[s0:s0 + CT].std()
            if sd < 1e-6: continue
            z = (x - mu) / sd; st_te = [s0 + CT + k * LL for k in range(5)]; ht, lt, yt = windows_from(z, st_te)
            st_tr = list(range(s0 + HH, s0 + CT - LL + 1, 2)); htr, ltr, ytr = windows_from(z, st_tr); ntr = len(st_tr); cut = int(0.75 * ntr)
            preds = {"pool_lin": POOL[False](feats(ht, lt, False)), "pool_quad": POOL[True](feats(ht, lt, True)), "sys_lin": SYS[False](feats(ht, lt, False)), "sys_quad": SYS[True](feats(ht, lt, True)),
                     "net_s12": net_pred(ht, lt, yt, 12.0), "net_s3": net_pred(ht, lt, yt, 3.0)}
            for q, nm in ((False, "ctx_lin"), (True, "ctx_quad")):
                Xtr = feats(htr, ltr, q); best = None
                for lam in LAMS:
                    f = ridge_fit(Xtr[:cut], ytr[:cut], lam); e = float(((f(Xtr[cut:]) - ytr[cut:]) ** 2).mean())
                    if best is None or e < best[0]: best = (e, lam)
                preds[nm] = ridge_fit(Xtr, ytr, best[1])(feats(ht, lt, q))
            for m, P in preds.items():
                for b, a, zz in BANDS: acc[m][b][0] += float(((P[:, a:zz] - yt[:, a:zz]) ** 2).sum()); acc[m][b][1] += float((yt[:, a:zz] ** 2).sum())
    return {m: {b: 1.0 - v[0] / (v[1] + 1e-12) for b, v in d.items()} for m, d in acc.items()}
rows = []
for r in dev:
    try:
        res = one_system(r); rows.append(res); print("S", r["name"], {m: round(res[m]["4-15"], 2) for m in ("pool_quad", "ctx_quad", "sys_quad", "net_s12")}, flush=True)
    except Exception as e: print("skip", r["name"], repr(e)[:100])
M = ("pool_lin", "pool_quad", "ctx_lin", "ctx_quad", "sys_lin", "sys_quad", "net_s12", "net_s3")
print(f"\n===== V3S: R2 of the chunk's DCT coefficients from the 32-sample history (median over {len(rows)} dev systems; 0 = no better than predicting zero) =====")
print(pd.DataFrame({b: {m: float(np.median([r_[m][b] for r_ in rows])) for m in M} for b, _, _ in BANDS}).round(3).to_string())
md = lambda m, b: float(np.median([r_[m][b] for r_ in rows]))
for b in ("1-3", "4-15"):
    print(f"band {b:5s}: net_s12 - pool_quad {md('net_s12', b) - md('pool_quad', b):+.3f} (P1 if |.|<0.05; P2 if < -0.15) | ctx_best - pool_quad {max(md('ctx_lin', b), md('ctx_quad', b)) - md('pool_quad', b):+.3f} (P3 if > 0.15) | sys_quad - pool_quad {md('sys_quad', b) - md('pool_quad', b):+.3f} (P4 if < 0.05)")
print("P5: max R2 over predictors in bands 1-3 / 4-15 :", round(max(md(m, "1-3") for m in M if not m.startswith("net")), 3), "/", round(max(md(m, "4-15") for m in M if not m.startswith("net")), 3), "(P5 if both < 0.10)")
