# LS2 stage 2: train distribution-correcting D with different losses on B's own rollouts; evaluate. CPU. Pre-registered 2026-11-27 (LS2 + amendment A1 + A2).
# Arms: D1 pointwise L1 | D2 patch energy | D3 CRPS + full-path energy | D4 CRPS + kernel | D5 CRPS + kernel + variogram | D6 hand-set statistics. Refs: B, P1_ctx, P1_c256.
import os, sys, time, copy, glob, math
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "ls"))
import numpy as np, pandas as pd, torch, torch.nn as nn
import dn_ls_scores as Z
OUT = os.path.join("results_confirm13", "ls"); CK = os.path.join(OUT, "ck"); os.makedirs(CK, exist_ok=True)
SYN = os.environ.get("LS_SYN", "0") == "1"; DRY = os.environ.get("LS_DRY", "0") == "1"
TYPES = ["C", "E", "W"]; TL = 384; TK = 32; NT = TL // TK
CAP = int(os.environ.get("LS_CAP", "8000")); EVEVERY = int(os.environ.get("LS_EVEVERY", "500")); PAT = int(os.environ.get("LS_PAT", "12")); BS = int(os.environ.get("LS_BS", "64")); KTR = int(os.environ.get("LS_K", "8")); KEV = 16
SIZE = {"S": (96, 2, 1), "M": (128, 2, 1), "L": (192, 3, 2)}[os.environ.get("LS_SIZE", "M")]
ARMS = os.environ.get("LS_ARMS", "D1,D2,D3,D4,D5,D6").split(","); STOPN = 600
def log(*a): print(*a, flush=True)
# ------------------------------------------------------------------ data
def load_pool():
    P = {}
    for t in TYPES:
        for sp in ("train", "stop"):
            if SYN:
                rng = np.random.default_rng(1 + TYPES.index(t)); n = 300 if sp == "train" else 100; e = rng.standard_normal((n, 512 + 768)); x = np.cumsum(e, 1) * 0.1; x = (x - x[:, :512].mean(1, keepdims=True)) / x[:, :512].std(1, keepdims=True)
                P[(t, sp)] = dict(x=x[:, :512].astype(np.float32), y=x[:, 512:].astype(np.float32), Pb=(x[:, 512:] * 0.5).astype(np.float32))
            else:
                z = np.load(os.path.join(OUT, f"pool_{t}_{sp}.npz")); P[(t, sp)] = {k: z[k] for k in ("x", "y", "Pb")}
    return P
def prep(d):
    """relative-to-last-context-value tensors."""
    last = d["x"][:, -1:]; T = lambda a: torch.from_numpy(np.ascontiguousarray(a, dtype=np.float32))
    return dict(x=T(d["x"] - last), Pb=T(d["Pb"] - last), y=T(d["y"][:, 384:] - last), last=T(last))
# ------------------------------------------------------------------ model
class Net(nn.Module):
    def __init__(s, d, ne, nd, nh=4, drop=0.1, zdim=16):
        super().__init__(); s.d, s.zdim = d, zdim; s.ce = nn.Linear(TK, d); s.re = nn.Linear(TK, d); s.pos = nn.Parameter(torch.randn(1, 16 + 24, d) * 0.02); s.q = nn.Parameter(torch.randn(1, NT, d) * 0.02)
        s.te = nn.Linear(TK, d); s.zp = nn.Linear(zdim, d)
        s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, nh, 4 * d, drop, "gelu", batch_first=True, norm_first=True), ne); s.dec = nn.TransformerDecoder(nn.TransformerDecoderLayer(d, nh, 4 * d, drop, "gelu", batch_first=True, norm_first=True), nd)
        s.norm = nn.LayerNorm(d); s.out = nn.Linear(d, TK); nn.init.zeros_(s.out.weight); nn.init.zeros_(s.out.bias)
    def forward(s, x, Pb, K=1, noise=True, gen=None):
        B = len(x); xc = x.reshape(B, 16, TK); pb = Pb.reshape(B, 24, TK); mem = s.enc(torch.cat([s.ce(xc), s.re(pb)], 1) + s.pos)           # (B,40,d)
        tail = pb[:, 12:]; qi = (s.te(tail) + s.q)[:, None].expand(B, K, NT, s.d)
        if noise: z = torch.randn(B, K, NT, s.zdim, generator=gen); qi = qi + s.zp(z)
        h = s.dec(qi.reshape(B * K, NT, s.d), mem.repeat_interleave(K, 0)); return s.out(s.norm(h)).reshape(B, K, TL)
def nparams(m): return sum(p.numel() for p in m.parameters())
# ------------------------------------------------------------------ losses
class Losses:
    def __init__(s, train, seed=0):
        Yall = torch.cat([train[t]["y"] for t in TYPES]); Ball = torch.cat([train[t]["Pb"][:, 384:] for t in TYPES]); rng = np.random.default_rng(seed); idx = torch.from_numpy(rng.choice(len(Yall), min(1500, len(Yall)), replace=False)); Y, Bt = Yall[idx], Ball[idx]
        s.S = {n: Z.median_scale(Y.numpy(), n) for n in ("raw", "diff", "pool8")}; s.edges = Z.band_edges(TL); s.pairs = Z.vario_pairs(TL, 64, 0); s.pairs_tr = s.pairs; s.training = False; s.w = torch.exp(-torch.arange(TL).float() / 96)
        def nb(fn):
            with torch.no_grad(): return float(np.mean([Z.norm_at_B(fn, Bt[a:a + 250], Y[a:a + 250]) for a in range(0, len(Y), 250)]))
        s.N = {"crps": nb(Z.crps), "pes": nb(Z.patch_es), "fes": nb(Z.full_es), "kall": nb(lambda X, y: Z.kernel_all(X, y, s.S)), "var": nb(lambda X, y: Z.vario_score(X, y, s.pairs))}
        log(f"  [loss] kernel scales {s.S} normalisers {s.N}")
    def vp(s): return s.pairs_tr if s.training else s.pairs
    def fn(s, arm):
        N, S = s.N, s.S
        if arm == "D1": return lambda X, y: (X[:, 0] - y).abs().mean(-1)
        if arm == "D2": return lambda X, y: Z.patch_es(X, y) / N["pes"]
        if arm == "D3": return lambda X, y: Z.crps(X, y) / N["crps"] + Z.full_es(X, y) / N["fes"]
        if arm == "D4": return lambda X, y: Z.crps(X, y) / N["crps"] + Z.kernel_all(X, y, S) / N["kall"]
        if arm == "D5": return lambda X, y: Z.crps(X, y) / N["crps"] + Z.kernel_all(X, y, S) / N["kall"] + Z.vario_score(X, y, s.vp()) / N["var"]
        if arm == "D6": return lambda X, y: Z.stat_loss(X[:, 0], y, s.edges, s.w)
        raise ValueError(arm)
def arm_K(arm): return 1 if arm in ("D1", "D6") else KTR
# ------------------------------------------------------------------ training
def batch(D, sizes, rng):
    parts = []
    for t, n in zip(TYPES, sizes): j = torch.from_numpy(rng.integers(0, len(D[t]["y"]), n)); parts.append([D[t][k][j] for k in ("x", "Pb", "y")])
    return [torch.cat([p[i] for p in parts]) for i in range(3)]
def train_arm(arm, train, stop, L, seed=0, name=None, init=None, lrp=5e-4, warm=500):
    name = name or arm; f = os.path.join(CK, f"{name}_{os.environ.get('LS_SIZE', 'M')}_s{seed}.pt"); K = arm_K(arm); noise = K > 1
    torch.manual_seed(seed); rng = np.random.default_rng(seed); net = Net(*SIZE)
    if init: net.load_state_dict(torch.load(init)["ema"]); log(f"  [{name}] warm start from {init}")
    ema = copy.deepcopy(net).eval(); lossf = L.fn(arm); log(f"[{arm}] params {nparams(net)/1e6:.2f}M K={K}")
    if os.path.exists(f): ema.load_state_dict(torch.load(f)["ema"]); log(f"  [{arm}] checkpoint loaded"); return ema
    dec, nodec = [], []
    for n_, p in net.named_parameters(): (nodec if (p.ndim < 2 or "norm" in n_ or n_.endswith("pos") or n_ == "q") else dec).append(p)
    opt = torch.optim.AdamW([dict(params=dec, weight_decay=0.05), dict(params=nodec, weight_decay=0.0)], lr=lrp, betas=(0.9, 0.95)); sizes = [BS // len(TYPES) + (1 if i < BS % len(TYPES) else 0) for i in range(len(TYPES))]
    lr_at = lambda it: lrp * min(1.0, it / warm) * (1e-5 / lrp + (1 - 1e-5 / lrp) * 0.5 * (1 + math.cos(math.pi * min(it, CAP) / CAP)))
    sx = {t: {k: stop[t][k][:STOPN] for k in ("x", "Pb", "y")} for t in TYPES}; curves, best, bad, run, t0 = [], (1e9, 0, None), 0, None, time.time()
    def stop_loss(m):
        g = torch.Generator().manual_seed(123); tot = 0.0; L.training = False
        with torch.no_grad():
            for t in TYPES:
                for a in range(0, STOPN, 100):
                    x, Pb, y = sx[t]["x"][a:a + 100], sx[t]["Pb"][a:a + 100], sx[t]["y"][a:a + 100]; X = Pb[:, 384:][:, None] + m(x, Pb, K, noise, g); tot += float(lossf(X, y).sum())
        return tot / (len(TYPES) * STOPN)
    for it in range(1, CAP + 1):
        net.train(); L.training = True; L.pairs_tr = Z.vario_pairs(TL, 64, it); x, Pb, y = batch(train, sizes, rng)
        for gp in opt.param_groups: gp["lr"] = lr_at(it)
        X = Pb[:, 384:][:, None] + net(x, Pb, K, noise); loss = lossf(X, y).mean(); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); run = float(loss) if run is None else 0.98 * run + 0.02 * float(loss)
        dcy = min(0.999, (1 + it) / (10 + it))
        with torch.no_grad():
            for pe, pn in zip(ema.parameters(), net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
        if it == 20: log(f"  [{arm}] {(time.time() - t0) / 20:.2f} s/step -> cap {CAP} = {(time.time() - t0) / 20 * CAP / 60:.0f} min")
        if it % EVEVERY == 0 or it == CAP:
            sc = stop_loss(ema); curves.append(dict(arm=arm, step=it, train=run, stop=sc)); log(f"  [{arm}] it {it} train {run:.4f} stop {sc:.4f} {time.time() - t0:.0f}s")
            if sc < best[0] * 0.999: best = (sc, it, copy.deepcopy(ema.state_dict())); bad = 0
            else: bad += 1
            if bad >= PAT: log(f"  [{arm}] early stop at {it}"); break
    pd.DataFrame(curves).to_csv(os.path.join(OUT, f"ls2_curves_{name}.csv"), index=False); ema.load_state_dict(best[2]); torch.save(dict(ema=best[2], step=best[1], stop=best[0]), f); log(f"  [{arm}] best step {best[1]} stop {best[0]:.4f} train {run:.4f}"); return ema.eval()
# ------------------------------------------------------------------ evaluation
def acf(a, lags):
    a = a - a.mean(1, keepdims=True); v = (a * a).mean(1) + 1e-9; return np.stack([(a[:, l:] * a[:, :-l]).mean(1) / v for l in lags], 1)
def probes(P, Y):
    p, y = P[:, 384:], Y[:, 384:]; lags = range(1, 33)
    inc = np.abs(np.sort(np.diff(p, axis=1), 1) - np.sort(np.diff(y, axis=1), 1)).mean(1)
    pabs = np.abs(acf(np.abs(p - p.mean(1, keepdims=True)), lags) - acf(np.abs(y - y.mean(1, keepdims=True)), lags)).mean(1); pac = np.abs(acf(p, lags) - acf(y, lags)).mean(1); return dict(p_inc=inc, p_abs=pabs, p_ac=pac)
def scores(Xd, y, L):
    """Xd (N,K,384) relative tail draws, y (N,384) relative truth; fair estimators."""
    out = {k: [] for k in ("crps", "full_es", "kernel", "vario")}
    with torch.no_grad():
        for a in range(0, len(y), 50):
            X, yy = Xd[a:a + 50], y[a:a + 50]; out["crps"].append(Z.crps(X, yy)); out["full_es"].append(Z.full_es(X, yy)); out["kernel"].append(Z.kernel_all(X, yy, L.S)); out["vario"].append(Z.vario_score(X, yy, L.pairs))
    return {k: torch.cat(v).numpy() for k, v in out.items()}
def evaluate(arm, net, L, rows, evalsets, G, tag=None):
    K = arm_K(arm); noise = K > 1; Ke = KEV if noise else 2
    for dn, d in evalsets.items():
        x, y, grp, Pb, ty = d["x"], d["y"], d["grp"], d["Pb"], d["ty"]; pr = prep(dict(x=x, y=y, Pb=Pb)); last = pr["last"].numpy(); g = torch.Generator().manual_seed(999)
        with torch.no_grad():
            if net is None: Xd = pr["Pb"][:, 384:][:, None].expand(-1, Ke, -1).contiguous()
            else: Xd = pr["Pb"][:, 384:][:, None] + (net(pr["x"], pr["Pb"], KEV, True, g) if noise else net(pr["x"], pr["Pb"], 1, False).expand(-1, 2, -1))
        tails = Xd.numpy() + last[:, None]; full = lambda t_: np.concatenate([Pb[:, :384], t_], 1); S = scores(Xd, pr["y"], L); div = Xd.std(1).mean(-1).numpy() / (y[:, 384:].std(1) + 1e-6)
        for ro, Pa in (("single", full(tails[:, 0])), ("median", full(np.median(tails, 1)))):
            M = G.metrics(Pa, y); M.update(probes(Pa, y))
            if ro == "single": M.update({"sc_" + k: v for k, v in S.items()}); M["diversity"] = div
            for g_ in sorted(set(grp)): m = grp == g_; rows.append(dict(dataset=dn, type=ty, arm=tag or arm, readout=ro, series=g_, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in M.items()}))
def main():
    t0 = time.time()
    if SYN:
        import types; G = types.SimpleNamespace(); KK = types.SimpleNamespace(project2=lambda init, ctx, d, n: init)
        def _m(P, Y):
            e = np.abs(P - Y); R = {f"mae{h}": e[:, :h].mean(1) for h in (96, 192, 336, 720)}; R["spread"] = P[:, 336:].std(1) / (Y[:, 336:].std(1) + 1e-6); R["psd"] = np.zeros(len(P)); R["marg"] = e.mean(1); R["vpt"] = np.zeros(len(P)); return R
        G.metrics = _m
    else: import gap_check as G, dn_l1_common as KK
    P = load_pool(); train = {t: prep(P[(t, "train")]) for t in TYPES}; stop = {t: prep(P[(t, "stop")]) for t in TYPES}; L = Losses(train)
    # B-shift diagnostic (reported before any D result)
    for t in TYPES:
        for sp, dd in (("train", P[(t, "train")]), ("stop", P[(t, "stop")])):
            M = G.metrics(dd["Pb"], dd["y"]); log(f"  [B-shift] {t} {sp}: mae96 {M['mae96'].mean():.3f} mae336 {M['mae336'].mean():.3f} mae720 {M['mae720'].mean():.3f} spread {np.clip(M['spread'], 0, 10).mean():.3f}")
    evalsets = {}
    for f in sorted(glob.glob(os.path.join("results_confirm13", "l1", "eval_*.npz"))):
        z = np.load(f, allow_pickle=True); evalsets[os.path.basename(f)[5:-4]] = dict(x=z["x"], y=z["y"], grp=z["grp"], Pb=z["Pb"], ty=str(z["ty"]))
    if SYN: evalsets = {"syn": dict(x=P[("C", "stop")]["x"][:60], y=P[("C", "stop")]["y"][:60], grp=np.repeat(np.arange(6), 10), Pb=P[("C", "stop")]["Pb"][:60], ty="C")}
    fr = os.path.join(OUT, "ls2_rows.csv" if not (SYN or DRY) else "ls2_rows_syn.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {r["arm"] for r in rows}
    if "B" not in done:
        evaluate("D6", None, L, rows, evalsets, G, tag="B")
        for nm, cf in (("P1_ctx", lambda x: x), ("P1_c256", lambda x: x[-256:])):
            ev2 = {}
            for dn, d in evalsets.items(): ev2[dn] = dict(d, Pb=np.concatenate([d["Pb"][:, :384], np.stack([KK.project2(d["Pb"][i, 384:], cf(d["x"][i]), None, 40) for i in range(len(d["x"]))])], 1))
            evaluate("D6", None, L, rows, ev2, G, tag=nm)
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [ref] done {time.time() - t0:.0f}s")
    for arm in ARMS:
        if arm in done: continue
        net = train_arm(arm, train, stop, L); evaluate(arm, net, L, rows, evalsets, G); pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [eval] {arm} {time.time() - t0:.0f}s")
    log(f"ls2 DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
