# ======================= CELL V3R (E2: where is the denoiser weak?  held-out-system denoising loss by noise level and DCT band; no training, ~1-2 min) =======================
# For fixed noise levels sigma, take real windows (same construction and normalisation as training), add noise, run the EMA denoiser exactly as in training (history on, mask 1),
# and report the EDM-normalised squared error per DCT band.  'skill' = 1 - loss_net / loss_wiener, where loss_wiener is the same error with the network switched off (F = 0, i.e. the pooled Gaussian skip alone).
# skill > 0: the network beats the pooled Wiener prior in that band at that sigma;  skill = 0 by construction for coefficients >= 64 (F = 0 there).
# Windows: TRAIN = the pretraining bank (what the net was trained on);  DEV = the dev systems' own series (never seen in training), one channel at a time, same Windows() construction.
# Pre-stated reading (medians over the dev systems; sigma bins are exact, windows random):
#   S1  skill in band 16-63 is < 0.10 at sigma 0.03-0.3 while skill in band 1-15 is > 0.30 at sigma 0.3-3   -> mid-band coefficients get almost no learned denoising (the isotropic-sigma problem, audit step 8).
#   S2  DEV skill is more than 0.10 below TRAIN skill in the same cell (bands 1-15 or 16-63)                  -> the net does not generalise to unseen systems (the pooled-training problem).
#   S3  DEV skill ~ TRAIN skill (gap < 0.05) and both small                                                  -> the net is not overfit; the limit is information (32-sample history) or capacity.
#   S4  skill at sigma 12 (generation regime) in band 0-3 vs band 4-15                                         -> how much of the generation from noise is actually driven by the history.
# Also printed: loss_wiener per band (how large the pooled-prior error is) and the share of windows' coefficients with s_j > sigma (training coverage proxy).
import numpy as np, pandas as pd, torch, corrlib as cl, confirm9 as c9
DEV_OUT = globals().get("DEV_OUT", "results_v3dev"); LL = c9.L; HH = c9.H
SIG = (0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 12.0); BANDS = [("0", 0, 1), ("1-3", 1, 4), ("4-15", 4, 16), ("16-31", 16, 32), ("32-63", 32, 64), ("64-127", 64, 128)]
@torch.no_grad()
def band_loss(net, W, sigma, n=2048, seed=0):
    rng = np.random.default_rng(seed); torch.manual_seed(seed)
    b = W.sample(n, rng); h = torch.from_numpy(b["hist"]); h_last = h[:, -1, :]; x0 = torch.from_numpy(b["chunk"]) - h_last[:, None, :]; hrel = h - h_last[:, None, :]
    c0 = net.to_coef(x0); sg = torch.full((n,), float(sigma)); cn = c0 + sg[:, None, None] * torch.randn_like(c0); mask = torch.ones(n)
    den, c_out = net.denoise_coef(cn, sg, hrel, h_last, mask, None)
    S = net.s_for(None, n); g2 = sg[:, None, None] ** 2; wien = (S ** 2 / (g2 + S ** 2)) * cn
    e_net = (((den - c0) / c_out) ** 2).mean((0, 1)).numpy(); e_wie = (((wien - c0) / c_out) ** 2).mean((0, 1)).numpy()     # [L]
    return e_net, e_wie, S[0, 0].numpy()
def table(W, name):
    out = {}
    for s in SIG:
        e_n, e_w, S = band_loss(cor.ema, W, s); out[s] = {b: (float(e_n[a:z].mean()), float(e_w[a:z].mean()), float((S[a:z] > s).mean())) for b, a, z in BANDS}
    return out
def to_arr(r):
    test, _ = c9.load_arrays(r); return np.ascontiguousarray(test.transpose(0, 2, 1).reshape(-1, test.shape[1], 1)).astype(np.float32)
torch.set_grad_enabled(False)
TR = table(cl.Windows(bank, LL, HH, 128, 6), "train")
DV = []
for r in dev:
    try: DV.append(table(cl.Windows(to_arr(r), LL, HH, 128, 6), r["name"]))
    except Exception as e: print("skip", r["name"], repr(e)[:80])
print(f"\nR: {len(DV)} dev systems with windows; train bank {bank.shape}")
def skill(t, s, b): e_n, e_w, _ = t[s][b]; return 1.0 - e_n / max(e_w, 1e-12)
for nm, tabs in (("TRAIN bank", [TR]), ("DEV systems (median over systems)", DV)):
    print(f"\n--- skill = 1 - loss_net/loss_wiener   [{nm}]   rows sigma, columns DCT band ---")
    print(pd.DataFrame({b: {s: float(np.median([skill(t, s, b) for t in tabs])) for s in SIG} for b, _, _ in BANDS}).round(2).to_string())
print("\n--- GAP  (train skill - dev skill) ---")
print(pd.DataFrame({b: {s: skill(TR, s, b) - float(np.median([skill(t, s, b) for t in DV])) for s in SIG} for b, _, _ in BANDS}).round(2).to_string())
print("\n--- loss_wiener (pooled prior alone), TRAIN bank: the error the network has to beat ---")
print(pd.DataFrame({b: {s: TR[s][b][1] for s in SIG} for b, _, _ in BANDS}).round(2).to_string())
print("\n--- share of coefficients with pooled s_j > sigma (coefficients that rise above the noise) ---")
print(pd.DataFrame({b: {s: TR[s][b][2] for s in SIG} for b, _, _ in BANDS}).round(2).to_string())
mid = [skill(TR, s, "16-31") for s in (0.03, 0.1, 0.3)] + [skill(TR, s, "32-63") for s in (0.03, 0.1, 0.3)]; low = [skill(TR, s, "1-3") for s in (0.3, 1.0, 3.0)] + [skill(TR, s, "4-15") for s in (0.3, 1.0, 3.0)]
print(f"\nS1 (train): mean skill mid-band(16-63) at sigma 0.03-0.3 = {np.mean(mid):.2f} (needs <0.10) | low-band(1-15) at sigma 0.3-3 = {np.mean(low):.2f} (needs >0.30)")
g = [skill(TR, s, b) - float(np.median([skill(t, s, b) for t in DV])) for s in (0.03, 0.1, 0.3, 1.0) for b in ("1-3", "4-15", "16-31", "32-63")]
print(f"S2/S3: mean train-minus-dev skill gap over bands 1-63, sigma 0.03-1 = {np.mean(g):+.3f} (S2 if > 0.10, S3 if < 0.05)")
print(f"S4 (train, sigma 12): skill band 0 {skill(TR, 12.0, '0'):.2f} | 1-3 {skill(TR, 12.0, '1-3'):.2f} | 4-15 {skill(TR, 12.0, '4-15'):.2f}")
