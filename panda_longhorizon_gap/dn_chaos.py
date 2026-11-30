# DENOISER ON CHAOTIC (T1 dev), unified-mechanism test.  Written 2026-11-26 BEFORE any denoiser number.  Design/readings: project doc
# "Unified-regression-plus-denoiser-design-and-readout-rules-2026-11-26" (+ its 2026-11-26 implementation addendum).
# B = RP_S_C seed 0 (Panda-anchored regression net, frozen).  D = EDM-style denoiser on 128-step chunks (DCT domain), trained on NOISED GROUND TRUTH,
# conditioned on (last 64 context steps rel. to last value, B's forecast for the chunk [dropped with p=0.25 so one net also gives the unconditioned D], sigma).
# Roles (hyperparameters FIXED now, not tuned): A = pure noise start, sigma 6 -> 0.02, 8 Heun steps; A0 = start at B + 1.0*noise, 6 steps; RF = start at B + 0.15*noise, 2 steps; A_unc = A without B's forecast.
# Rollout: each chunk's output is fed back as context (768 steps); NS independent rollouts per arm; distribution metrics = mean of per-rollout metrics, MAE also reported from the per-step MEDIAN trajectory (arm name + "_med").
# Controls: B chain, residual bootstrap on B (residual blocks from training triples), hand-off (B 384 steps then IAAFT of context).
import os, sys, time, math
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd, torch, torch.nn as nn
import lane_chaos as L, suite as S, gap_check as G
C, H, TT = S.C, S.H, 768; DEV = S.DEV
DRY = os.environ.get("DN_DRY", "0") == "1"
OUTD = os.path.join("results_confirm13", "dn_chaos_dry" if DRY else "dn_chaos"); os.makedirs(os.path.join(OUTD, "ck"), exist_ok=True)
STEPS = 150 if DRY else int(os.environ.get("DN_STEPS", "6000")); NS = 2 if DRY else int(os.environ.get("DN_NS", "8")); NSRF = 2 if DRY else 4
DSEEDS = [int(s) for s in os.environ.get("DN_SEEDS", "0,1").split(",")]; NH = 64
ROLES = {"A": (6.0, 8), "A0": (1.0, 6), "RF": (0.15, 2)}
def log(*a): print(*a, flush=True)
def _fourier_emb(c, dim=16):
    freqs = torch.exp(torch.linspace(0, math.log(30.0), dim // 2, device=c.device)); a = c[:, None] * freqs[None, :] * 2 * math.pi; return torch.cat([torch.sin(a), torch.cos(a)], 1)
def _dct_matrix(Lc):
    from scipy.fft import dct
    return dct(np.eye(Lc), axis=0, norm="ortho").astype(np.float32)
class _Block(nn.Module):
    def __init__(s, h, cd):
        super().__init__(); s.ln = nn.LayerNorm(h); s.fc1 = nn.Linear(h, h); s.fc2 = nn.Linear(h, h); s.film = nn.Linear(cd, 2 * h)
    def forward(s, x, cond):
        g, b = s.film(cond).chunk(2, -1); y = s.ln(x) * (1 + g) + b; return x + s.fc2(nn.functional.silu(s.fc1(y)))
class DNet(nn.Module):
    def __init__(s, Lc=128, nh=NH, hidden=384, nb=3):
        super().__init__(); s.L, s.nh = Lc, nh; s.register_buffer("dct", torch.from_numpy(_dct_matrix(Lc))); s.register_buffer("s", torch.ones(Lc))
        s.inp = nn.Linear(Lc + Lc + nh, hidden); s.blocks = nn.ModuleList([_Block(hidden, 16) for _ in range(nb)]); s.out = nn.Linear(hidden, Lc); nn.init.zeros_(s.out.weight); nn.init.zeros_(s.out.bias)
    def to_coef(s, x): return x @ s.dct.t()
    def from_coef(s, c): return c @ s.dct
    def den(s, c, sigma, bc, hist, mask):
        sg = sigma[:, None]; s2, g2 = s.s ** 2, sg ** 2; c_skip = s2 / (g2 + s2); c_out = sg * s.s / torch.sqrt(g2 + s2); c_in = 1.0 / torch.sqrt(g2 + s2)
        feats = torch.cat([c_in * c, mask[:, None] * bc / s.s, hist], 1); h = s.inp(feats); cond = _fourier_emb(torch.log(sigma) / 4.0)
        for b in s.blocks: h = b(h, cond)
        return c_skip * c + c_out * s.out(h), c_out
def load_B():
    arm, r, _ = L.get_arm("S:C", 0, True, {}, False, True, "F"); return arm, r, L.arm_step(arm, r, True, 0, "F")
def build_triples(arm):
    RO = {"C": L.build_ro("C")}; RP = L.build_rp("C", RO); out = {}
    for sp in ("train", "stop"):
        D = RP[sp]; X, F, Y = D["x"], D["F"], D["y"]; last = X[:, -1:]; Bf = arm.predict(X, F, (F - last).astype(np.float32), np.zeros(len(X), int))
        out[sp] = dict(X=X, F=F, Y=Y, Bf=Bf)
        log(f"  [triples] {sp}: n {len(X)} | mean|B-Panda| {np.abs(Bf - F).mean():.4f} | mean|Y-Panda| {np.abs(Y - F).mean():.4f} | mean|Y-B| {np.abs(Y - Bf).mean():.4f} | ratio |B-F|/|Y-F| {np.abs(Bf - F).mean() / np.abs(Y - F).mean():.4f}")
    return out
def T(a): return torch.from_numpy(np.asarray(a, np.float32)).to(DEV)
def train_d(tr, seed):
    f = os.path.join(OUTD, "ck", f"D_s{seed}.pt"); net = DNet().to(DEV); ema = DNet().to(DEV)
    if os.path.exists(f): ck = torch.load(f, map_location=DEV); ema.load_state_dict(ck["ema"]); log(f"  [ck] loaded D s{seed}"); return ema.eval()
    torch.manual_seed(seed); rng = np.random.default_rng(seed); X, Y, Bf = tr["train"]["X"], tr["train"]["Y"], tr["train"]["Bf"]; last = X[:, -1:]
    hist, yrel, brel = T((X - last)[:, -NH:]), T(Y - last), T(Bf - last); c0, bc = net.to_coef(yrel), net.to_coef(brel)
    s = c0.std(0).clamp_min(1e-3); net.s.copy_(s); ema.s.copy_(s); ema.load_state_dict(net.state_dict())
    Xs, Ys, Bs = tr["stop"]["X"], tr["stop"]["Y"], tr["stop"]["Bf"]; ls = Xs[:, -1:]; hs, c0s, bcs = T((Xs - ls)[:, -NH:]), net.to_coef(T(Ys - ls)), net.to_coef(T(Bs - ls))
    opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=0.0); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1e-3, total_steps=STEPS, pct_start=0.05); bs = 256; n = len(X); t0 = time.time()
    for it in range(STEPS):
        j = torch.from_numpy(rng.integers(0, n, bs)).to(DEV); sigma = torch.exp(-1.0 + 1.4 * torch.randn(bs, device=DEV)); cn = c0[j] + sigma[:, None] * torch.randn_like(c0[j])
        mask = (torch.rand(bs, device=DEV) > 0.25).float(); den, c_out = net.den(cn, sigma, bc[j], hist[j], mask); loss = (((den - c0[j]) / c_out) ** 2).mean()
        opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
        with torch.no_grad():
            d = min(0.999, (1 + it) / (10 + it))
            for pe, pn in zip(ema.parameters(), net.parameters()): pe.mul_(d).add_(pn.detach(), alpha=1 - d)
        if it % 1000 == 0 or it == STEPS - 1:
            with torch.no_grad():
                g = torch.Generator(device="cpu").manual_seed(0); sg = torch.exp(-1.0 + 1.4 * torch.randn(len(hs), generator=g)).to(DEV); cs = c0s + sg[:, None] * torch.randn(c0s.shape, generator=g).to(DEV)
                dd, co = ema.den(cs, sg, bcs, hs, torch.ones(len(hs), device=DEV)); dm, _ = ema.den(cs, sg, bcs, hs, torch.zeros(len(hs), device=DEV))
                log(f"    [D s{seed}] it {it} train {loss.item():.4f} | stop (cond) {(((dd - c0s) / co) ** 2).mean().item():.4f} (uncond) {(((dm - c0s) / co) ** 2).mean().item():.4f} | {time.time() - t0:.0f}s")
    torch.save(dict(ema=ema.state_dict()), f); return ema.eval()
@torch.no_grad()
def sample(net, ctx, Bf, role, mask_on, gen):
    sig0, K = ROLES[role]; out = []
    for i in range(0, len(ctx), 512):
        c, b = ctx[i:i + 512], Bf[i:i + 512]; n = len(c); last = c[:, -1:]; hist = T((c - last)[:, -NH:]); bc = net.to_coef(T(b - last)); mask = torch.full((n,), float(mask_on), device=DEV)
        ts = list(sig0 * (0.02 / sig0) ** 0 * np.ones(1)) if False else [(sig0 ** (1 / 7) + k / max(K - 1, 1) * (0.02 ** (1 / 7) - sig0 ** (1 / 7))) ** 7 for k in range(K)] + [0.0]
        eps = torch.randn(n, net.L, generator=gen).to(DEV); x = (bc if role != "A" else 0.0) + ts[0] * eps
        for k in range(K):
            t, t1 = ts[k], ts[k + 1]; sg = torch.full((n,), t, device=DEV); d, _ = net.den(x, sg, bc, hist, mask); d = (x - d) / t; xn = x + (t1 - t) * d
            if t1 > 0: sg1 = torch.full((n,), t1, device=DEV); d2, _ = net.den(xn, sg1, bc, hist, mask); d2 = (xn - d2) / t1; xn = x + (t1 - t) * 0.5 * (d + d2)
            x = xn
        out.append(last + net.from_coef(x).cpu().numpy())
    return np.concatenate(out).astype(np.float32)
def rows_from(rows, arm, seed, Ms, EVd, Pmed=None):
    M = {k: np.mean([m[k] for m in Ms], 0) for k in Ms[0]}
    for g in sorted(set(EVd["grp"])):
        m = EVd["grp"] == g; rows.append(dict(dataset="T1", type="C", arm=arm, seed=seed, series=g, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in M.items()}))
def main():
    EV = L.eval_sets()["T1"]
    if DRY: sel = np.arange(0, len(EV["x"]), max(1, len(EV["x"]) // 48))[:48]; EV = dict(x=EV["x"][sel], y=EV["y"][sel], grp=EV["grp"][sel], period=None, type="C")
    fres = os.path.join(OUTD, "dn_rows.csv"); rows = pd.read_csv(fres).to_dict("records") if os.path.exists(fres) else []; done = {(r["arm"], r["seed"]) for r in rows}; save = lambda: pd.DataFrame(rows).to_csv(fres, index=False)
    armB, rB, bstep = load_B(); tr = build_triples(armB); x = EV["x"]; y = EV["y"]; resid = (tr["train"]["Y"] - tr["train"]["Bf"]).astype(np.float32)
    def ev_arm(name, seed, stepfn_maker, ns, with_med=True):
        if (name, seed) in done: return
        t0 = time.time(); Ps = [G.chain(stepfn_maker(r), x) for r in range(ns)]; Ms = [G.metrics(P, y) for P in Ps]; rows_from(rows, name, seed, Ms, EV)
        if with_med and ns > 1:
            Pm = np.median(np.stack(Ps), 0); rows_from(rows, name + "_med", seed, [G.metrics(Pm, y)], EV)
        done.add((name, seed)); save(); log(f"  [roll] {name} s{seed}: {ns} rollouts {time.time() - t0:.0f}s")
    # controls
    ev_arm("B", -1, lambda r: bstep, 1, False)
    ev_arm("boot", -1, lambda r: (lambda rg: (lambda h: bstep(h) + resid[rg.integers(0, len(resid), len(h))]))(np.random.default_rng(100 + r)), NS)
    if ("handoff_B", -1) not in done:
        Pb = G.chain(bstep, x); Ph = np.concatenate([Pb[:, :384], G.iaaft_roll(x, 384, 9)], 1); rows_from(rows, "handoff_B", -1, [G.metrics(Ph, y)], EV); done.add(("handoff_B", -1)); save(); log("  [ref] handoff_B done")
    for sd in DSEEDS:
        net = train_d(tr, sd)
        for role in ("A", "A0", "RF"):
            def mk(r, role=role): gen = torch.Generator().manual_seed(1000 * sd + r); return lambda h: sample(net, h, bstep(h), role, 1, gen)
            ev_arm(f"D_{role}", sd, mk, NSRF if role == "RF" else NS)
        def mku(r): gen = torch.Generator().manual_seed(7000 + 1000 * sd + r); return lambda h: sample(net, h, np.repeat(h[:, -1:], H, 1), "A", 0, gen)
        ev_arm("D_Aunc", sd, mku, NS)
    log("dn chaos DONE")
if __name__ == "__main__": main()
