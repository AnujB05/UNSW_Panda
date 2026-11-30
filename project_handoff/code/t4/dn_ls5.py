# LS5: interpolating between the point readout (unprojected tail) and the distribution readout (projected tail). Pre-registered 2026-11-28 (LS5).
import os, sys, time, math, copy, glob
import numpy as np, pandas as pd, torch, torch.nn as nn
import dn_ls4a as A4                       # sets SUITE_OUT before suite/gap_check are imported
import dn_ls2 as M, dn_ls_scores as Z, gap_check as G, dn_l1_common as KK, suite as S
OUT = M.OUT; SYN = M.SYN; ALPHAS = [0.0, 0.25, 0.5, 0.75, 1.0]; TAUS = [0.0, 0.25, 0.5, 0.75, 1.0]; LAMS = [0.0, 0.03, 0.1, 0.3, 1.0]; CWE = ("C", "E", "W")
def log(*a): print(*a, flush=True)
def add_rows(rows, dn, ty, arm, A, y, grp):
    Mt = G.metrics(A, y); Mt.update(M.probes(A, y))
    for g in sorted(set(grp)): m = grp == g; rows.append(dict(dataset=dn, type=ty, arm=arm, series=g, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in Mt.items()}))
def load_entries(P):
    E = []
    if SYN:
        for t in CWE: d = P[(t, "stop")]; E.append(dict(dn="syn" + t, ty=t, x=d["x"][:60], y=d["y"][:60], Pb=d["Pb"][:60], grp=np.repeat(np.arange(6), 10)))
    else:
        for f in sorted(glob.glob(os.path.join("results_confirm13", "l1", "eval_*.npz"))):
            z = np.load(f, allow_pickle=True); E.append(dict(dn=os.path.basename(f)[5:-4], ty=str(z["ty"]), x=z["x"], y=z["y"], Pb=z["Pb"], grp=z["grp"]))
    for dn, d in A4.datasets().items():
        Wn = S.eval_windows(d["ev"], d["nper"], np.random.default_rng(7), hor=768); x = np.concatenate([e[1] for e in Wn]); y = np.concatenate([e[2] for e in Wn])[:, :768]; grp = np.concatenate([[e[0]] * len(e[1]) for e in Wn])
        E.append(dict(dn=dn, ty=dn, x=x, y=y, Pb=G.chain_panda(x, "ls4_" + dn), grp=grp))
    return E
def get_proj(e):
    f = os.path.join(OUT, f"ls5_proj_{e['dn']}.npz")
    if os.path.exists(f) and not SYN: return np.load(f)["p"]
    p = (e["Pb"][:, 384:] * 0.9 if SYN else np.stack([KK.project2(e["Pb"][i, 384:], e["x"][i], None, 40) for i in range(len(e["x"]))]).astype(np.float32))
    if not SYN: np.savez(f, p=p)
    return p
# ------------------------------------------------------------------ lambda-conditioned network
class NetL(M.Net):
    def __init__(s, d, ne, nd, nh=4, drop=0.1):
        super().__init__(d, ne, nd, nh, drop); s.pe = nn.Linear(M.TK, d); s.pos2 = nn.Parameter(torch.randn(1, 12, d) * 0.02); s.le = nn.Linear(1, d)
    def forward(s, x, Pb, Pp, lam):
        B = len(x); xc = x.reshape(B, 16, M.TK); pb = Pb.reshape(B, 24, M.TK); pp = Pp.reshape(B, 12, M.TK); l = s.le(lam[:, None])[:, None]
        m = torch.cat([s.ce(xc) + s.pos[:, :16], s.re(pb) + s.pos[:, 16:], s.pe(pp) + s.pos2], 1) + l; mem = s.enc(m); qi = s.te(pb[:, 12:]) + s.q + l
        return s.out(s.norm(s.dec(qi, mem))).reshape(B, M.TL)
def mkD(P, Pp):
    D = {}
    for t in CWE:
        a, b = M.prep(P[(t, "train")]), M.prep(Pp[(t, "train")]); s_, s2 = M.prep(P[(t, "stop")]), M.prep(Pp[(t, "stop")])
        D[t] = (dict(x=a["x"], Pb=a["Pb"], Pp=b["Pb"][:, 384:], y=a["y"]), dict(x=s_["x"], Pb=s_["Pb"], Pp=s2["Pb"][:, 384:], y=s_["y"]))
    return D
def train_lam(D, seed=0):
    f = os.path.join(M.CK, "LAM_M_s0.pt"); torch.manual_seed(seed); rng = np.random.default_rng(seed); net = NetL(*M.SIZE); ema = copy.deepcopy(net).eval(); edges = Z.band_edges(M.TL)
    if os.path.exists(f): ema.load_state_dict(torch.load(f)["ema"]); log("  [LAM] checkpoint loaded"); return ema
    lf = lambda X, y, lam: (X - y).abs().mean(-1) + lam * (Z.w1_marg(X, y) + Z.log_psd_dist(X, y, edges)); STOPN = M.STOPN; CAP, EV, PAT, BS = M.CAP, M.EVEVERY, M.PAT, M.BS
    sx = {t: {k: D[t][1][k][:STOPN] for k in ("x", "Pb", "Pp", "y")} for t in CWE}
    with torch.no_grad(): base = {lam: float(np.mean([lf(sx[t]["Pb"][:, 384:], sx[t]["y"], lam).mean() for t in CWE])) for lam in LAMS}
    log(f"  [LAM] B-tail stop losses {base}")
    def stop_loss(m):
        tot = 0.0
        with torch.no_grad():
            for lam in LAMS:
                v = []
                for t in CWE:
                    d = sx[t]; X = d["Pb"][:, 384:] + m(d["x"], d["Pb"], d["Pp"], torch.full((len(d["x"]),), lam)); v.append(lf(X, d["y"], lam).mean())
                tot += float(np.mean([float(a) for a in v])) / base[lam]
        return tot / len(LAMS)
    dec, nodec = [], []
    for n_, p in net.named_parameters(): (nodec if (p.ndim < 2 or "norm" in n_ or n_ in ("pos", "pos2", "q")) else dec).append(p)
    opt = torch.optim.AdamW([dict(params=dec, weight_decay=0.05), dict(params=nodec, weight_decay=0.0)], lr=5e-4, betas=(0.9, 0.95)); sizes = [BS // 3 + (1 if i < BS % 3 else 0) for i in range(3)]
    lr_at = lambda it: 5e-4 * min(1.0, it / 500) * (1e-5 / 5e-4 + (1 - 1e-5 / 5e-4) * 0.5 * (1 + math.cos(math.pi * min(it, CAP) / CAP))); best, bad, run, t0, curves = (1e9, 0, None), 0, None, time.time(), []
    for it in range(1, CAP + 1):
        net.train(); parts = []
        for t, n in zip(CWE, sizes): j = torch.from_numpy(rng.integers(0, len(D[t][0]["y"]), n)); parts.append([D[t][0][k][j] for k in ("x", "Pb", "Pp", "y")])
        x, Pb, Pp, y = [torch.cat([p[i] for p in parts]) for i in range(4)]; lam = torch.from_numpy(rng.choice(LAMS, BS).astype(np.float32))
        for gp in opt.param_groups: gp["lr"] = lr_at(it)
        X = Pb[:, 384:] + net(x, Pb, Pp, lam); loss = lf(X, y, lam).mean(); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); run = float(loss) if run is None else 0.98 * run + 0.02 * float(loss)
        dcy = min(0.999, (1 + it) / (10 + it))
        with torch.no_grad():
            for pe, pn in zip(ema.parameters(), net.parameters()): pe.mul_(dcy).add_(pn.detach(), alpha=1 - dcy)
        if it == 20: log(f"  [LAM] {(time.time() - t0) / 20:.2f} s/step -> cap {CAP} = {(time.time() - t0) / 20 * CAP / 60:.0f} min")
        if it % EV == 0 or it == CAP:
            sc = stop_loss(ema); curves.append(dict(step=it, train=run, stop=sc)); log(f"  [LAM] it {it} train {run:.4f} stop(rel to B) {sc:.4f} {time.time() - t0:.0f}s")
            if sc < best[0] * 0.999: best = (sc, it, copy.deepcopy(ema.state_dict())); bad = 0
            else: bad += 1
            if bad >= PAT: log(f"  [LAM] early stop at {it}"); break
    pd.DataFrame(curves).to_csv(os.path.join(OUT, "ls5_curves_LAM.csv"), index=False); ema.load_state_dict(best[2]); torch.save(dict(ema=best[2], step=best[1], stop=best[0]), f); log(f"  [LAM] best step {best[1]} stop {best[0]:.4f}"); return ema.eval()
def main():
    t0 = time.time(); P = M.load_pool(); E = load_entries(P); fr = os.path.join(OUT, "ls5_rows.csv" if not (SYN or M.DRY) else "ls5_rows_syn.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {r["arm"] for r in rows}
    PR = {e["dn"]: get_proj(e) for e in E}; log(f"  [ls5] {len(E)} sets, projections done {time.time() - t0:.0f}s")
    if "BLEND_1.0" not in done:
        for e in E:
            for a in ALPHAS: add_rows(rows, e["dn"], e["ty"], f"BLEND_{a}", np.concatenate([e["Pb"][:, :384], (1 - a) * e["Pb"][:, 384:] + a * PR[e["dn"]]], 1), e["y"], e["grp"])
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [blend] done {time.time() - t0:.0f}s")
    f5 = os.path.join(M.CK, "D5_M_s0.pt")
    if "TAU_1.0" not in done and os.path.exists(f5):
        net = M.Net(*M.SIZE); net.load_state_dict(torch.load(f5)["ema"]); net.eval()
        for e in E:
            if e["ty"] not in CWE: continue
            pr = M.prep(dict(x=e["x"], y=e["y"], Pb=e["Pb"])); last = pr["last"].numpy(); g = torch.Generator().manual_seed(999)
            with torch.no_grad(): Xd = pr["Pb"][:, 384:][:, None] + net(pr["x"], pr["Pb"], M.KEV, True, g)
            T = Xd.numpy() + last[:, None]; med = np.median(T, 1)
            for tau in TAUS: add_rows(rows, e["dn"], e["ty"], f"TAU_{tau}", np.concatenate([e["Pb"][:, :384], med + tau * (T[:, 0] - med)], 1), e["y"], e["grp"])
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [tau] done {time.time() - t0:.0f}s")
    elif not os.path.exists(f5): log("  [tau] D5 checkpoint missing, skipped")
    if "LAM_1.0" not in done:
        Pp = {}
        for (t, sp), d in P.items(): Pp[(t, sp)] = dict(d, Pb=(d["Pb"] * 0.9 if SYN else np.load(os.path.join(OUT, f"pool_{t}_{sp}_proj.npz"))["Pb"]))
        net = train_lam(mkD(P, Pp))
        for e in E:
            if e["ty"] not in CWE: continue
            pr = M.prep(dict(x=e["x"], y=e["y"], Pb=e["Pb"])); last = pr["last"].numpy(); pp = torch.from_numpy((PR[e["dn"]] - last).astype(np.float32))
            for lam in LAMS:
                with torch.no_grad(): X = pr["Pb"][:, 384:] + net(pr["x"], pr["Pb"], pp, torch.full((len(pp),), lam))
                add_rows(rows, e["dn"], e["ty"], f"LAM_{lam}", np.concatenate([e["Pb"][:, :384], X.numpy() + last], 1), e["y"], e["grp"])
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [lam] done {time.time() - t0:.0f}s")
    log(f"ls5 DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
