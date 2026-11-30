# L1 stage C: train statistics heads (mixed + per-type), evaluate STATS and end-to-end projection arms. Pre-registered 2026-11-27 (Learned-target-statistics-L1-preregistration).
import os, sys, time, copy, glob
os.environ.setdefault("SUITE_OUT", os.path.join("results_confirm13", "l1"))
import numpy as np, pandas as pd, torch, torch.nn as nn
import gap_check as G, dn_l1_common as K
OUT = os.path.join("results_confirm13", "l1"); TYPES = ["C", "E", "W"]
def log(*a): print(*a, flush=True)
class Head(nn.Module):
    def __init__(s, din, dout):
        super().__init__(); s.net = nn.Sequential(nn.Linear(din, 256), nn.GELU(), nn.Dropout(0.1), nn.Linear(256, 256), nn.GELU(), nn.Dropout(0.1), nn.Linear(256, dout)); nn.init.zeros_(s.net[-1].weight); nn.init.zeros_(s.net[-1].bias)
    def forward(s, x): return s.net(x)
def train_head(Ftr, Dtr, Fst, Dst, tag, seed=0):
    torch.manual_seed(seed); rng = np.random.default_rng(seed); mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6; ds = Dtr.std(0) + 1e-6; T = lambda a: torch.from_numpy(np.asarray(a, np.float32))
    Xt, Yt, Xs, Ys = T((Ftr - mu) / sd), T(Dtr / ds), T((Fst - mu) / sd), T(Dst / ds); net = Head(Xt.shape[1], Yt.shape[1]); opt = torch.optim.AdamW(net.parameters(), lr=1e-3, weight_decay=1e-4); best = (1e9, 0, None); bad = 0
    for it in range(1, 8001):
        net.train(); idx = torch.from_numpy(rng.integers(0, len(Xt), 256)); loss = ((net(Xt[idx]) - Yt[idx]) ** 2).mean(); opt.zero_grad(); loss.backward(); opt.step()
        if it % 100 == 0:
            net.eval()
            with torch.no_grad(): sc = float(((net(Xs) - Ys) ** 2).mean())
            if sc < best[0] * 0.999: best = (sc, it, copy.deepcopy(net.state_dict())); bad = 0
            else: bad += 1
            if it % 1000 == 0: log(f"    [{tag}] it {it} train {loss.item():.4f} stop {sc:.4f} (identity {float((Ys ** 2).mean()):.4f})")
            if bad >= 10: break
    net.load_state_dict(best[2]); net.eval(); log(f"  [{tag}] used step {best[1]} stop {best[0]:.4f} vs identity {float((Ys ** 2).mean()):.4f}")
    def pred(F):
        with torch.no_grad(): return net(T((F - mu) / sd)).numpy() * ds
    return pred
def main():
    t0 = time.time(); W = {t: {sp: np.load(os.path.join(OUT, f"win_{t}_{sp}.npz")) for sp in ("train", "stop")} for t in TYPES}
    cat = lambda sp, k, ts: np.concatenate([W[t][sp][k] for t in ts]); heads = {"mix": train_head(cat("train", "F", TYPES), cat("train", "D", TYPES), cat("stop", "F", TYPES), cat("stop", "D", TYPES), "mixed")}
    for t in TYPES: heads[t] = train_head(W[t]["train"]["F"], W[t]["train"]["D"], W[t]["stop"]["F"], W[t]["stop"]["D"], f"type_{t}")
    rows, srows = [], []; rng = np.random.default_rng(31)
    for f in sorted(glob.glob(os.path.join(OUT, "eval_*.npz"))):
        dn = os.path.basename(f)[5:-4]; z = np.load(f, allow_pickle=True); x, y, grp, Pb, ty = z["x"], z["y"], z["grp"], z["Pb"], str(z["ty"]); F = K.feats(x); Dt = K.targets(x, y[:, 384:768]); P = {"mix": heads["mix"](F), "type": heads[ty](F)}
        for hn, Dp in P.items(): srows.append(dict(dataset=dn, type=ty, head=hn, q_ratio=float(((Dp[:, :33] - Dt[:, :33]) ** 2).mean() / (Dt[:, :33] ** 2).mean()), a_ratio=float(((Dp[:, 33:] - Dt[:, 33:]) ** 2).mean() / (Dt[:, 33:] ** 2).mean())))
        def arm(ctxf, dd):
            return np.concatenate([Pb[:, :384], np.stack([K.project2(Pb[i, 384:], ctxf(i), None if dd is None else dd[i], 40) for i in range(len(x))])], 1)
        arms = {"B": Pb, "P1_ctx": arm(lambda i: x[i], None), "P1_c256": arm(lambda i: x[i, -256:], None), "P1_L_mix": arm(lambda i: x[i], P["mix"]), "P1_L_type": arm(lambda i: x[i], P["type"])}
        for an, Pa in arms.items():
            M = G.metrics(Pa, y)
            for g in sorted(set(grp)): m = grp == g; rows.append(dict(dataset=dn, type=ty, arm=an, series=g, **{k: float(np.clip(v[m], 0, 10).mean() if k == "spread" else v[m].mean()) for k, v in M.items()}))
        log(f"  [eval] {dn} {time.time() - t0:.0f}s"); pd.DataFrame(rows).to_csv(os.path.join(OUT, "l1_rows.csv"), index=False); pd.DataFrame(srows).to_csv(os.path.join(OUT, "l1_stats.csv"), index=False)
    log(f"l1c DONE {time.time() - t0:.0f}s")
if __name__ == "__main__": main()
