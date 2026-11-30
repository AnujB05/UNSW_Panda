# Diagnostics P1-P3 (pre-registered 2026-11-26 before any number).  No training.
import os, sys, copy, time
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "lane_chaos"))
import numpy as np, pandas as pd, torch
import dn_chaos as DC, dn_chaos2 as D2, lane_chaos as L, suite as S, gap_check as G
C, H = S.C, S.H; DEV = S.DEV; OUTD = os.path.join("results_confirm13", "dn_diag"); os.makedirs(OUTD, exist_ok=True); log = DC.log
def wiener_of(net):
    w = copy.deepcopy(net); torch.nn.init.zeros_(w.out.weight); torch.nn.init.zeros_(w.out.bias); return w.eval()
def main():
    EV = L.eval_sets()["T1"]; x, y, grp = EV["x"], EV["y"], EV["grp"]; armB, rB, bstep = DC.load_B(); tr = DC.build_triples(armB)
    TB = np.load(os.path.join("results_confirm13", "dn2", f"tf_B_{len(x)}.npy")); ctxs = [np.concatenate([x, y[:, :H * k]], 1)[:, -C:] for k in range(6)]
    nets = {sd: DC.train_d(tr, sd) for sd in DC.DSEEDS}; out = []
    # ---------------- P2: loss by noise level
    bins = [(0.02, 0.1), (0.1, 0.3), (0.3, 1.0), (1.0, 3.0), (3.0, 10.0)]
    def loss_bin(net, trip, lo, hi, n=2000):
        X, Y, Bf = trip["X"][:n], trip["Y"][:n], trip["Bf"][:n]; last = X[:, -1:]; hist, c0, bc = DC.T((X - last)[:, -DC.NH:]), net.to_coef(DC.T(Y - last)), net.to_coef(DC.T(Bf - last))
        g = torch.Generator().manual_seed(0); sg = torch.exp(torch.empty(len(X)).uniform_(np.log(lo), np.log(hi), generator=g)).to(DEV); cn = c0 + sg[:, None] * torch.randn(c0.shape, generator=g).to(DEV)
        with torch.no_grad(): d, co = net.den(cn, sg, bc, hist, torch.ones(len(X), device=DEV))
        return float((((d - c0) / co) ** 2).mean())
    for sd, net in nets.items():
        w = wiener_of(net)
        for lo, hi in bins:
            r = dict(test="P2", seed=sd, bin=f"{lo}-{hi}")
            for sp in ("train", "stop"):
                lw, ld = loss_bin(w, tr[sp], lo, hi), loss_bin(net, tr[sp], lo, hi); r[f"{sp}_wiener"], r[f"{sp}_D1"], r[f"{sp}_improve"] = lw, ld, 1 - ld / lw
            out.append(r); log(f"  [P2] s{sd} sigma {lo}-{hi}: held-out Wiener {r['stop_wiener']:.3f} D1 {r['stop_D1']:.3f} (improve {r['stop_improve']:.1%}) | train improve {r['train_improve']:.1%}")
    # ---------------- P1 and P3: teacher-forced chunks
    def cont(P, ctx): return dict(first=float(np.abs(P[:, 0] - ctx[:, -1]).mean()), rough=float(np.abs(np.diff(P, axis=1)).mean()))
    for k in (0, 2):
        Y = y[:, H * k:H * (k + 1)]; ct = cont(Y, ctxs[k]); out.append(dict(test="P3", arm="truth", chunk=k + 1, **ct)); out.append(dict(test="P3", arm="B", chunk=k + 1, **cont(TB[k], ctxs[k])))
    for sd, net in nets.items():
        w = wiener_of(net)
        for nm, nt, role in [("D1_A", net, "A"), ("D1_A0", net, "A0"), ("D1_RF", net, "RF"), ("Wiener_A", w, "A"), ("Wiener_A0", w, "A0")]:
            gen = torch.Generator().manual_seed(11 + sd)
            for k in range(6):
                P = DC.sample(nt, ctxs[k], TB[k], role, 1, gen); M = D2.chunk_metrics(P, y[:, H * k:H * (k + 1)])
                if k >= 2: pass
                r = dict(test="P1", arm=nm, seed=sd, chunk=k + 1, marg=float(M["marg"].mean()), mae=float(M["mae"].mean()), spread=float(M["spread"].mean()), **cont(P, ctxs[k])); out.append(r)
    R = pd.DataFrame(out); R.to_csv(os.path.join(OUTD, "diag_rows.csv"), index=False)
    p1 = R[(R.test == "P1") & (R.chunk >= 3)].groupby(["arm", "seed"])[["marg", "mae", "spread"]].mean(); log("\n[P1] teacher-forced chunks 3-6 (marg, mae, spread):\n" + p1.round(3).to_string())
    p3 = R[(R.test.isin(["P1", "P3"])) & (R.chunk.isin([1, 3]))].groupby(["test", "arm", "chunk"])[["first", "rough"]].mean(); log("\n[P3] continuity (first-step offset from last context value, step roughness):\n" + p3.round(3).to_string())
    log("diag DONE")
if __name__ == "__main__": main()
