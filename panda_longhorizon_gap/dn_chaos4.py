# D4: time-domain denoisers (T-MLP, T-Trans). Pre-registered 2026-11-27 before any number (project doc Time-domain-denoiser-D4-preregistration).
import os, sys, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd, torch, torch.nn as nn
import dn_chaos3 as D3, dn_chaos as DC, dn_chaos2 as D2, lane_chaos as L, suite as S, gap_check as G
C, H = S.C, S.H; DEV = S.DEV; NH = DC.NH; DRY = DC.DRY; log = DC.log; T = DC.T
OUTD = os.path.join("results_confirm13", "dn4_dry" if DRY else "dn4"); os.makedirs(OUTD, exist_ok=True)
SEEDS4 = [int(s) for s in os.environ.get("DN4_SEEDS", "0").split(",")]
class TMLP(D3.DNet3):
    def to_coef(s, x): return x
    def from_coef(s, c): return c
class TTrans(nn.Module):
    def __init__(s, d=96, nl=3, nh=4):
        super().__init__(); s.L = H; s.register_buffer("s", torch.ones(H)); s.hp = nn.Linear(16, d); s.cp = nn.Linear(48, d); s.pos = nn.Parameter(torch.randn(1, 12, d) * 0.02); s.sig = nn.Linear(16, d)
        s.tf = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, nh, 4 * d, dropout=0.0, activation="gelu", batch_first=True, norm_first=True), nl); s.norm = nn.LayerNorm(d); s.out = nn.Linear(d, 16)
        nn.init.zeros_(s.out.weight); nn.init.zeros_(s.out.bias)
    def to_coef(s, x): return x
    def from_coef(s, c): return c
    def den(s, c, sigma, prefix, m, hist):
        B = len(c); sg = sigma[:, None]; s2, g2 = s.s ** 2, sg ** 2; c_skip = s2 / (g2 + s2); c_out = sg * s.s / torch.sqrt(g2 + s2); c_in = 1.0 / torch.sqrt(g2 + s2)
        ch = torch.cat([(c_in * c).reshape(B, 8, 16), prefix.reshape(B, 8, 16), m.reshape(B, 8, 16)], -1); tok = torch.cat([s.hp(hist.reshape(B, 4, 16)), s.cp(ch)], 1) + s.pos + s.sig(DC._fourier_emb(torch.log(sigma) / 4.0))[:, None]
        F = s.out(s.norm(s.tf(tok))[:, 4:]).reshape(B, H); return c_skip * c + c_out * F, c_out
def main():
    EV = L.eval_sets()["T1"]
    if DRY: sel = np.arange(0, len(EV["x"]), max(1, len(EV["x"]) // 48))[:48]; EV = dict(x=EV["x"][sel], y=EV["y"][sel], grp=EV["grp"][sel], period=None, type="C")
    x, y, grp = EV["x"], EV["y"], EV["grp"]; armB, rB, bstep = DC.load_B(); RO = L.build_ro("C"); data = D3.chunks_from(RO)
    ctxs = [np.concatenate([x, y[:, :H * k]], 1)[:, -C:] for k in range(6)]; f2 = os.path.join("results_confirm13", "dn2", f"tf_B_{len(x)}.npy"); fB = os.path.join(D3.OUTD, f"tf_B_{len(x)}.npy")
    TB = np.load(f2) if os.path.exists(f2) else (np.load(fB) if os.path.exists(fB) else None)
    if TB is None: TB = np.stack([bstep(c) for c in ctxs]); np.save(fB, TB)
    fr = os.path.join(OUTD, "tf4_rows.csv"); rows = pd.read_csv(fr).to_dict("records") if os.path.exists(fr) else []; done = {(r["arm"], r["seed"]) for r in rows}
    fR = os.path.join(OUTD, "dn4_rows.csv"); R3 = pd.read_csv(fR).to_dict("records") if os.path.exists(fR) else []; d3 = {(r["arm"], r["seed"]) for r in R3}
    def add(arm, seed, k, P):
        M = D2.chunk_metrics(P, y[:, H * k:H * (k + 1)]); first = np.abs(P[:, 0] - ctxs[k][:, -1])
        for g in sorted(set(grp)): mm = grp == g; rows.append(dict(arm=arm, seed=seed, chunk=k + 1, series=g, first=float(first[mm].mean()), **{a: float(v[mm].mean()) for a, v in M.items()}))
    for sd in SEEDS4:
        for an, cls in (("Tmlp", TMLP), ("Ttr", TTrans)):
            D3.DNet3 = cls
            for tag, use in ((an + "b", False), (an, True)):
                net = D3.train3(data, sd, use, tag); ks = [0] if not use else [1, 32, 64]
                arms = [(f"{tag}_A" + (f"_k{k}" if use else ""), "A", k) for k in ks] + [(f"{tag}_A0" + (f"_k{k}" if use else ""), "A0", k) for k in ks]
                for nm, role, k in arms:
                    if (nm, sd) not in done:
                        gen = torch.Generator().manual_seed(500 + sd + len(nm)); t0 = time.time()
                        for c in range(6): add(nm, sd, c, D3.sample3(net, ctxs[c], TB[c], role, k, gen))
                        done.add((nm, sd)); pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [tf] {nm} s{sd}: {time.time() - t0:.0f}s")
                if not use: continue
                for nm, role, k in [a for a in arms if (a[1] == "A" and a[2] == 1) or (a[1] == "A0" and a[2] == 32)]:
                    if (nm, sd) in d3: continue
                    t0 = time.time(); gen = torch.Generator().manual_seed(900 + sd + len(nm)); Ps = [G.chain(lambda h, gen=gen, role=role, k=k: D3.sample3(net, h, bstep(h), role, k, gen), x) for _ in range(D3.NS3)]
                    DC.rows_from(R3, nm, sd, [G.metrics(P, y) for P in Ps], EV); DC.rows_from(R3, nm + "_med", sd, [G.metrics(np.median(np.stack(Ps), 0), y)], EV); d3.add((nm, sd)); pd.DataFrame(R3).to_csv(fR, index=False); log(f"  [roll] {nm} s{sd}: {D3.NS3} rollouts {time.time() - t0:.0f}s")
    log("dn4 DONE")
if __name__ == "__main__": main()
