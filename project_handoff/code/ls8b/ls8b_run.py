# LS8b runner (pre-registration claude/LS8b-preregistration-2026-11-28). Phases: A (oracle decomposition), B (predictability leaderboard), C (predicted-target projection vs matched blend).
import os, sys, time, json, numpy as np, pandas as pd
import ls8b_lib as L, dn_l1_common as KK
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
D = "/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"; OUT = "/home/claude/ls8b/out/"; SMALL = int(os.environ.get("LS8B_N", "0"))
EVAL = {"T1": "C", "ETTh1": "E", "ETTh2": "E", "ETTm1": "E", "ETTm2": "E", "weather": "W"}; TY = ("C", "E", "W"); A8 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]; LV9 = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
EB = np.unique(np.round(np.geomspace(1, 192, 9)).astype(int)); BANDS = [(EB[i], EB[i + 1] if i < len(EB) - 2 else 193) for i in range(len(EB) - 1)]
def log(*a): print(*a, flush=True)
def load_eval():
    E = []
    for dn, ty in EVAL.items():
        z = np.load(D + f"l1/eval_{dn}.npz", allow_pickle=True); k = SMALL or len(z["x"]); E.append(dict(dn=dn, ty=ty, x=z["x"][:k].astype(np.float64), y=z["y"][:k].astype(np.float64), Pb=z["Pb"][:k].astype(np.float64), grp=z["grp"][:k]))
    return E
def load_pool(t, sp):
    z = np.load(D + f"ls/pool_{t}_{sp}.npz"); k = SMALL or len(z["x"]); return dict(x=z["x"][:k].astype(np.float64), y=z["y"][:k].astype(np.float64), Pb=z["Pb"][:k].astype(np.float64))
full = lambda Pb, tail: np.concatenate([Pb[:, :384], tail.astype(np.float32)], 1)
# ---------------------------------------------------------------- Part A
def phaseA():
    rows = []; fr = OUT + "ls8b_A_rows.csv"
    for e in load_eval():
        R = e["Pb"][:, 384:]; Cc = L.comps_from_ctx(e["x"]); Co = L.comps_from_tail(e["y"][:, 384:]); yt = e["y"][:, 384:]
        L.add_rows(rows, e["dn"], e["ty"], "BASE", e["Pb"], e["y"], e["grp"])
        for l in "01":
            for s in "01":
                for m in "01":
                    for p in "abcd": code = l + s + m + p; L.add_rows(rows, e["dn"], e["ty"], f"A_{code}", full(e["Pb"], L.arm_projection(R, Cc, Co, code)), e["y"], e["grp"])
        Fy, Fr = np.fft.rfft(yt, axis=1), np.fft.rfft(R, axis=1)
        L.add_rows(rows, e["dn"], e["ty"], "AP_trueamp_Rphase", full(e["Pb"], np.fft.irfft(np.abs(Fy) * np.exp(1j * np.angle(Fr)), n=L.n, axis=1)), e["y"], e["grp"])
        L.add_rows(rows, e["dn"], e["ty"], "AP_Ramp_truephase", full(e["Pb"], np.fft.irfft(np.abs(Fr) * np.exp(1j * np.angle(Fy)), n=L.n, axis=1)), e["y"], e["grp"])
        pd.DataFrame(rows).to_csv(fr, index=False); log(f"  [A] {e['dn']} done")
# ---------------------------------------------------------------- targets / features
def band_stats(T):  # T (N,len) -> log power fractions in 8 bands from the amplitude spectrum resampled to n bins
    F = KK.amp_base(T - T.mean(1, keepdims=True), L.n); P = F ** 2 * L.Wt; tot = P.sum(1, keepdims=True) + 8e-8
    return np.stack([np.log((P[:, lo:hi].sum(1, keepdims=True) + 1e-8) / tot)[:, 0] for lo, hi in BANDS], 1)
def stats(T):
    T = np.asarray(T, np.float64); mu = T.mean(1); sd = np.maximum(T.std(1), 1e-2); u = (T - mu[:, None]) / sd[:, None]; d = np.diff(T, axis=1)
    return dict(level=mu[:, None], scale=np.log(sd)[:, None], shape=np.quantile(u, LV9, axis=1).T, spec=band_stats(T), rough=np.log(np.maximum(d.std(1), 1e-3) / sd)[:, None])
def targets_and_baselines(x, R, y):
    m = x.mean(1, keepdims=True); s = np.maximum(x.std(1, keepdims=True), 0.1); xs, Rs, ys = (x - m) / s, (R - m) / s, (y - m) / s
    T = stats(ys); e = ys - Rs; ac1 = (np.sum((e - e.mean(1, keepdims=True))[:, 1:] * (e - e.mean(1, keepdims=True))[:, :-1], 1) / (np.sum((e - e.mean(1, keepdims=True)) ** 2, 1) + 1e-9))
    T["res_logstd"] = np.log(np.maximum(e.std(1), 1e-2))[:, None]; T["res_mean"] = e.mean(1)[:, None]; T["res_acf1"] = ac1[:, None]
    B = {"ctx": stats(xs), "R": stats(Rs), "last128": stats(xs[:, -128:])}
    t = np.arange(128) - 63.5; sl = ((xs[:, -128:] - xs[:, -128:].mean(1, keepdims=True)) * t).sum(1) / (t ** 2).sum(); B["trend"] = {"level": (xs[:, -128:].mean(1) + 256 * sl)[:, None]}
    return T, B
def features(x, R):
    m = x.mean(1, keepdims=True); s = np.maximum(x.std(1, keepdims=True), 0.1); xs, Rs = (x - m) / s, (R - m) / s; F1 = KK.feats(xs).astype(np.float64)
    q = np.quantile(Rs, KK.LEV, axis=1).T; sb = KK.band_mean(np.log(np.abs(np.fft.rfft(Rs, axis=1)) + 1e-6), KK.E_T); d = np.diff(Rs, axis=1)
    ac1 = np.sum((Rs - Rs.mean(1, keepdims=True))[:, 1:] * (Rs - Rs.mean(1, keepdims=True))[:, :-1], 1) / (np.sum((Rs - Rs.mean(1, keepdims=True)) ** 2, 1) + 1e-9)
    return np.nan_to_num(np.concatenate([F1, q, sb, Rs.mean(1, keepdims=True), Rs.std(1, keepdims=True), d.std(1, keepdims=True), ac1[:, None], q - F1[:, :33]], 1))
GROUPS = ["level", "scale", "shape", "spec", "rough", "res_logstd", "res_mean", "res_acf1"]; BL_G = {g: ["ctx", "R", "last128"] for g in ("level", "scale", "shape", "spec", "rough")}; BL_G["level"].append("trend")
def prep_set(d):
    T, B = targets_and_baselines(d["x"], d["Pb"][:, 384:], d["y"][:, 384:]); d["T"], d["B"], d["F"] = T, B, features(d["x"], d["Pb"][:, 384:]); return d
def fit_models(tr, st):
    """one joint multi-output fit per config (Ridge x5, MLP x4); returns dict config -> predict function."""
    Xtr = tr["F"]; sc = StandardScaler().fit(Xtr); Xs = np.clip(sc.transform(Xtr), -10, 10); Y = np.concatenate([tr["T"][g] for g in GROUPS], 1); mu, sd = Y.mean(0), Y.std(0) + 1e-9; Ys = (Y - mu) / sd; cfg = {}
    for a in (0.1, 1, 10, 100, 1000): r = Ridge(alpha=a).fit(Xs, Ys); cfg[f"ridge_{a}"] = r
    for h in ((32,), (64, 64)):
        for l2 in (1e-3, 1e-1): cfg[f"mlp_{h}_{l2}"] = MLPRegressor(hidden_layer_sizes=h, alpha=l2, max_iter=200, early_stopping=True, random_state=0).fit(Xs, Ys)
    sl = {}; i = 0
    for g in GROUPS: k = tr["T"][g].shape[1]; sl[g] = (i, i + k); i += k
    pred = lambda c, d: cfg[c].predict(np.clip(sc.transform(d["F"]), -10, 10)) * sd + mu
    return cfg, pred, sl, Y.mean(0), sl
def phaseB_C():
    EV = load_eval(); res = {}; lead = []; rowsC = []; gate = {}; tcache = {}
    for t in TY:
        t0 = time.time(); tr, st = prep_set(load_pool(t, "train")), prep_set(load_pool(t, "stop")); evs = [prep_set(e) for e in EV if e["ty"] == t]; log(f"[{t}] prepared {time.time() - t0:.0f}s")
        cfg, pred, sl, ymean, _ = fit_models(tr, st); log(f"[{t}] models fitted {time.time() - t0:.0f}s")
        P_st = {c: pred(c, st) for c in cfg}; P_ev = [{c: pred(c, e) for c in cfg} for e in evs]; sel = {}
        Ytr = {g: tr["T"][g].mean(0, keepdims=True) for g in GROUPS}
        for g in GROUPS:
            a, b = sl[g]; err = {c: np.abs(P_st[c][:, a:b] - st["T"][g]).mean() for c in cfg}; best = min(err, key=err.get); sel[g] = best
            bs = {k: np.abs(st["B"][k][g] - st["T"][g]).mean() for k in BL_G.get(g, []) if g in st["B"][k]}; bs["const"] = np.abs(Ytr[g] - st["T"][g]).mean()
            ref = [bs[k] for k in ("ctx", "R", "const") if k in bs]; gate[(t, g)] = bool(err[best] <= 0.9 * min(ref)) if g in ("level", "scale", "shape", "spec") else None
            # eval leaderboard
            sid = np.concatenate([e["dn"] + "|" + e["grp"].astype(str) for e in evs]); ev_model = np.concatenate([np.abs(P_ev[i][best][:, a:b] - evs[i]["T"][g]).mean(1) for i in range(len(evs))])
            base_err = {k: np.concatenate([np.abs(e["B"][k][g] - e["T"][g]).mean(1) for e in evs]) for k in BL_G.get(g, []) if g in evs[0]["B"][k]}; base_err["const"] = np.concatenate([np.abs(Ytr[g] - e["T"][g]).mean(1) for e in evs])
            us = np.unique(sid); sm = lambda v: np.array([v[sid == u].mean() for u in us]); mser = sm(ev_model); rng = np.random.default_rng(0)
            for k, be in base_err.items():
                ber = sm(be); red = 1 - mser.mean() / ber.mean(); bi = [1 - mser[ix].mean() / ber[ix].mean() for ix in (rng.integers(0, len(us), len(us)) for _ in range(500))]
                lead.append(dict(type=t, group=g, baseline=k, model=best, stop_model=err[best], stop_base=bs.get(k, np.nan), eval_model=mser.mean(), eval_base=ber.mean(), rel_red=red, ci_lo=np.percentile(bi, 2.5), ci_hi=np.percentile(bi, 97.5), frac_series_win=float((mser < ber).mean()), n_series=len(us)))
        pd.DataFrame(lead).to_csv(OUT + "ls8b_B_leaderboard.csv", index=False); log(f"[{t}] leaderboard done; gates { {g: gate[(t, g)] for g in GROUPS[:4]} } sel {sel} {time.time() - t0:.0f}s")
        # ---- Part C
        def predcomps(d, P):
            x = d["x"]; m, s = x.mean(1), np.maximum(x.std(1), 0.1); Cc = L.comps_from_ctx(x); out = {}
            out["L"] = dict(Cc, mu=m + s * P[:, sl["level"][0]]) if gate[(t, "level")] else None
            out["S"] = dict(Cc, sig=s * np.exp(P[:, sl["scale"][0]])) if gate[(t, "scale")] else None
            if gate[(t, "shape")]:
                a, b = sl["shape"]; qc = np.quantile(Cc["u"], LV9, axis=1).T; dd = P[:, a:b] - qc; df = np.stack([np.interp(np.linspace(0, 1, L.n), [0] + LV9 + [1], [0, *r, 0]) for r in dd]); u = np.maximum.accumulate(Cc["u"] + df, axis=1); u = (u - u.mean(1, keepdims=True)) / (u.std(1, keepdims=True) + 1e-12); out["M"] = dict(Cc, u=u)
            else: out["M"] = None
            if gate[(t, "spec")]:
                a, b = sl["spec"]; fp = np.exp(P[:, a:b]); fp = fp / fp.sum(1, keepdims=True); se = Cc["se"].copy(); pw = L.Wt * se ** 2
                for j, (lo, hi) in enumerate(BANDS): fc = pw[:, lo:hi].sum(1) + 1e-12; se[:, lo:hi] *= np.clip(np.sqrt(fp[:, j] / fc), 0.1, 10)[:, None]
                out["P"] = dict(Cc, se=L.unit_shape(se, None))
            else: out["P"] = None
            return Cc, out
        def proj(R, Cc, pc, fams):
            pick = lambda k: pc[k] if (k in fams and pc[k] is not None) else Cc
            C = dict(L=pick("L"), S=pick("S"), M=pick("M"), P=(pick("P"), "se")); tq, amp = L.build(C, *"0000"); return L.project3(R, tq, amp)
        fam_list = [f for f in "LSMP" if gate[(t, {"L": "level", "S": "scale", "M": "shape", "P": "spec"}[f])]]
        families = {f"PRED_{f}": [f] for f in fam_list}
        if len(fam_list) > 1: families["PRED_all"] = fam_list
        log(f"[{t}] Part C families: {list(families)}")
        sets = [("stop_" + t, st, P_st[sel["level"]] if False else None)] + [(e["dn"], e, None) for e in evs]
        Pst_full = {g: P_st[sel[g]][:, sl[g][0]:sl[g][1]] for g in GROUPS}; Pev_full = [{g: P_ev[i][sel[g]][:, sl[g][0]:sl[g][1]] for g in GROUPS} for i in range(len(evs))]
        for si, (dn, d, _) in enumerate(sets):
            Pg = Pst_full if si == 0 else Pev_full[si - 1]; Pcat = np.zeros((len(d["x"]), sum(sl[g][1] - sl[g][0] for g in GROUPS))); 
            for g in GROUPS: Pcat[:, sl[g][0]:sl[g][1]] = Pg[g]
            Cc, pc = predcomps(d, Pcat); R = d["Pb"][:, 384:]; grp = np.arange(len(d["x"])) if si == 0 else d["grp"]
            L.add_rows(rowsC, dn, t, "BASE", d["Pb"], d["y"], grp)
            Pctx = proj(R, Cc, pc, []); 
            for a in A8: L.add_rows(rowsC, dn, t, f"BLEND8_{a}", full(d["Pb"], (1 - a) * R + a * Pctx), d["y"], grp)
            for fam, fs in families.items():
                Pf = proj(R, Cc, pc, fs)
                for a in A8: L.add_rows(rowsC, dn, t, f"{fam}_{a}", full(d["Pb"], (1 - a) * R + a * Pf), d["y"], grp)
            pd.DataFrame(rowsC).to_csv(OUT + "ls8b_C_rows.csv", index=False)
        log(f"[{t}] Part C done {time.time() - t0:.0f}s")
    json.dump({f"{k[0]}|{k[1]}": v for k, v in gate.items()}, open(OUT + "ls8b_gates.json", "w"))
if __name__ == "__main__":
    ph = sys.argv[1]; t0 = time.time()
    if ph == "A": phaseA()
    else: phaseB_C()
    log(f"ls8b {ph} DONE {time.time() - t0:.0f}s")
