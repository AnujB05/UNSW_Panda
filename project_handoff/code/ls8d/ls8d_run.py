import os, time, numpy as np, pandas as pd
import ls8b_lib as L, ls8d_ops as O2, ls8c_run as C8
OUT = "/home/claude/ls8d/out/"; STEPS = int(os.environ.get("LS8D_STEPS", "2000")); LG = [0.06, 0.1, 0.3, 1.0, 3.0, 10.0]
FAM = {"XW": dict(wm=1.0, wp=1.0, raw=False), "XPSD": dict(wm=0.0, wp=1.0, raw=False), "XMARG": dict(wm=1.0, wp=0.0, raw=False), "XRAW": dict(wm=1.0, wp=1.0, raw=True)}
full = C8.full
import json
CK = OUT + "ck/"; os.makedirs(CK, exist_ok=True)
def cached(key, fn):
    """checkpoint: fn() -> (list_of_row_dicts, diag_dict); results stored per arm, skipped on restart."""
    f = CK + key + ".json"
    if os.path.exists(f): d = json.load(open(f)); return d["rows"], d["diag"], True
    r, d = fn(); json.dump(dict(rows=r, diag=d), open(f + ".tmp", "w"), default=lambda o: o.item() if hasattr(o, "item") else str(o)); os.replace(f + ".tmp", f); return r, d, False
def main():
    rows, diag, t0 = [], [], time.time()
    for t in "CEW":
        S = C8.sets_for(t); X = np.concatenate([s["x"] for s in S]); Pb = np.concatenate([s["Pb"] for s in S]); R = Pb[:, 384:]; cut = np.cumsum([0] + [len(s["x"]) for s in S])
        Cc = L.comps_from_ctx(X); P = L.arm_projection(R, Cc, Cc, "000a")
        def emit_rows(arm, tail):
            rr = []
            for s, a, b in zip(S, cut[:-1], cut[1:]): L.add_rows(rr, s["dn"], t, arm, full(s["Pb"], tail[a:b]), s["y"], s["grp"])
            return rr
        rows += emit_rows("BASE", R)
        for a in C8.A8: rows += emit_rows(f"BLEND8_{a}", (1 - a) * R + a * P)
        k = min(200, len(S[0]["x"])); cr = []; Xk, Pk, Yk = S[0]["x"][:k], S[0]["Pb"][:k], S[0]["y"][:k]
        for nm, kw in (("sN", dict(steps=STEPS)), ("s3N", dict(steps=3 * STEPS)), ("lr02", dict(steps=STEPS, lr=0.02))):
            def fn(kw=kw, nm=nm):
                o, d = O2.prox(Pk, Xk, 1.0, diag=True, **kw); r = []; L.add_rows(r, "conv", t, nm, full(Pk, o), Yk, np.arange(k)); return r, dict(type=t, kind="conv_" + nm, **d)
            r, d, hit = cached(f"{t}_conv_{nm}", fn); cr += r; diag.append(d); print(f"[{t}] conv {nm} {'(cached)' if hit else ''} {d} {time.time() - t0:.0f}s", flush=True)
        pd.DataFrame(cr).to_csv(OUT + f"ls8d_conv_{t}.csv", index=False)
        for fam, kw in FAM.items():
            for l in LG:
                def fn(kw=kw, l=l, fam=fam):
                    o, d = O2.prox(Pb, X, l, steps=STEPS, diag=True, **kw); return emit_rows(f"{fam}_{l}", o), dict(type=t, kind=f"{fam}_{l}", **d)
                r, d, hit = cached(f"{t}_{fam}_{l}", fn); rows += r; diag.append(d); print(f"[{t}] {fam} l={l} {'(cached)' if hit else ''} {d} {time.time() - t0:.0f}s", flush=True)
            pd.DataFrame(rows).to_csv(OUT + "ls8d_rows.csv", index=False); pd.DataFrame(diag).to_csv(OUT + "ls8d_diag.csv", index=False)
    print("DONE", flush=True)
main()
