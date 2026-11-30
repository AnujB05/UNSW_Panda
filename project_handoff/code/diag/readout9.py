"""
readout9.py -- pre-stated read-out rules for confirm9.  Thresholds are constants HERE; they were written before any confirm9 result existed.  Do not edit them after seeing numbers
(if you must, say so in the write-up and report both).

Unit of analysis: a held-out SYSTEM (x difficulty level), never a series.  Series are used only inside a system for the paired test.
Primary metric: kl_rg (state-space KL real||generated on the 2048-step tail, context-normalised).  Lower is better.
Per-system outcome of corrector arm V (v1 or v2, whichever had the lower validation score3) against baseline B:
    win   if mean_i(kl_B - kl_V) > 0 and paired z > Z_DEC;   loss if mean < 0 and z < -Z_DEC;   tie otherwise
Validity gate: a system counts for a metric only if BOTH the IAAFT surrogate and the AR surrogate of the real tail are >= VALID_X times the real-vs-real floor on that metric.
Aggregation: per stratum (chaotic / regular / real), over valid systems: wins, losses, ties; exact sign test on wins vs losses; median log ratio and 95% bootstrap CI over systems.
Outcomes
  GO       V beats panda AND beats the best context-only baseline AND beats knn_cw AND (knn_md where defined)   -- in chaotic: wins/(wins+losses) >= WIN_FRAC, sign p < 0.05, CI of median log ratio > 0
           AND do-no-harm in regular: losses vs panda <= HARM_FRAC of valid regular systems
  PARTIAL  V beats panda and context-only baselines but not the kNN baselines   (the corrector is useful relative to its own base, analog still dominates)
  NO-GO    anything else, in particular: V does not beat panda on a majority of valid chaotic systems, or context-only/kNN baselines beat V everywhere
Intuition (NOT decision) outputs: Spearman of per-system log ratio against novelty, chunk_lyap, D, lam, with bootstrap CI over systems; within-system difficulty slope (level 1 -> 3 -> 9).
These are correlational; systems differ in many ways at once and the corrector is unoptimised (see design note).
"""
import glob, os, pickle, math, json
import numpy as np
from scipy.stats import binomtest, spearmanr

Z_DEC, VALID_X, WIN_FRAC, HARM_FRAC, EPS = 2.0, 3.0, 0.60, 0.25, 0.05
CONTEXT_ONLY = ("parrot", "ar", "iaaft_ctx")
KNNS = ("knn_cw", "knn_md")
METRICS = ("kl_rg", "psd_hel2", "w1", "dc_abs")


def load_results(out_dir):
    return [pickle.load(open(p, "rb")) for p in sorted(glob.glob(os.path.join(out_dir, "c9_*.pkl")))]


def valid(res, key="kl_rg"):
    v = res.get("valid")
    if not v or key not in v: return None
    f, ia, ar = v[key]; sep = lambda x: (x - f) / (abs(f) + 0.02)
    return bool(sep(ia) >= VALID_X and sep(ar) >= VALID_X)


def paired(res, base, v, key="kl_rg"):
    a, b = res["per"].get(base), res["per"].get(v)
    if a is None or b is None: return None
    d = np.asarray(a[key]) - np.asarray(b[key]); d = d[np.isfinite(d)]
    if len(d) < 2: return None
    se = d.std(ddof=1) / math.sqrt(len(d)); z = d.mean() / se if se > 0 else (np.inf * np.sign(d.mean()) if d.mean() != 0 else 0.0)
    lr = float(np.log((np.mean(a[key]) + EPS) / (np.mean(b[key]) + EPS)))
    return dict(win=bool(d.mean() > 0 and z > Z_DEC), loss=bool(d.mean() < 0 and z < -Z_DEC), z=float(z), log_ratio=lr)


def pick_variant(sel):
    """v1 or v2 by validation score3 (min over its grid)."""
    return "v1" if min(sel["t1"].values()) <= min(sel["t2"].values()) else "v2"


def system_table(results, sel, metrics=METRICS):
    V = pick_variant(sel); rows = []
    for r in results:
        g = r["reg"]; best_ctx = None
        meds = {a: np.median(r["per"][a]["kl_rg"]) for a in CONTEXT_ONLY if a in r["per"]}
        if meds: best_ctx = min(meds, key=meds.get)
        row = dict(name=g["name"], stratum=g["stratum"], split=g["split"], level=g["level"], D=r["D"], n=r["n"], novelty=g.get("novelty"), chunk_lyap=g.get("chunk_lyap"), lam=g.get("lam"),
                   valid_kl=valid(r), variant=V, best_ctx=best_ctx)
        for B in ("panda", *CONTEXT_ONLY, *KNNS, "best_ctx", "flat_v2"):
            bb = best_ctx if B == "best_ctx" else B
            if bb is None: continue
            for m in metrics:
                p = paired(r, bb, V, m)
                if p: row[f"{B}:{m}:win"], row[f"{B}:{m}:loss"], row[f"{B}:{m}:lr"] = p["win"], p["loss"], p["log_ratio"]
        rows.append(row)
    return rows


def aggregate(rows, B, stratum, metric="kl_rg", seed=0):
    rs = [r for r in rows if r["stratum"] == stratum and r["split"] == "test" and r.get("valid_kl") and f"{B}:{metric}:win" in r]
    if not rs: return None
    w = sum(r[f"{B}:{metric}:win"] for r in rs); l = sum(r[f"{B}:{metric}:loss"] for r in rs); lrs = np.array([r[f"{B}:{metric}:lr"] for r in rs])
    p = binomtest(int(w), int(w + l), 0.5).pvalue if (w + l) > 0 else np.nan
    rng = np.random.default_rng(seed); bs = [np.median(rng.choice(lrs, len(lrs))) for _ in range(2000)]
    return dict(n=len(rs), win=int(w), loss=int(l), tie=len(rs) - int(w) - int(l), sign_p=float(p), med_lr=float(np.median(lrs)), ci=(float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))))


def verdict(rows):
    A = lambda B, s="chaotic", m="kl_rg": aggregate(rows, B, s, m)
    def beats(B):
        a = A(B)
        return bool(a and a["win"] / max(a["win"] + a["loss"], 1) >= WIN_FRAC and a["sign_p"] < 0.05 and a["ci"][0] > 0)
    b_panda, b_ctx = beats("panda"), beats("best_ctx")
    knn_ok = all(beats(k) for k in KNNS if A(k))
    reg = A("panda", "regular"); harm = (reg["loss"] / reg["n"]) if reg else None
    if b_panda and b_ctx and knn_ok and (harm is None or harm <= HARM_FRAC): out = "GO"
    elif b_panda and b_ctx: out = "PARTIAL"
    else: out = "NO-GO"
    return dict(outcome=out, beats_panda=b_panda, beats_best_ctx=b_ctx, beats_knn=knn_ok, regular_harm_frac=harm)


def covariate_intuition(rows, B="panda", metric="kl_rg", seed=0):
    """Spearman(per-system log ratio, covariate) over test chaotic systems at level 3, with bootstrap CI over systems.  Correlational only."""
    rs = [r for r in rows if r["stratum"] == "chaotic" and r["split"] == "test" and r["level"] == 3 and r.get("valid_kl") and f"{B}:{metric}:lr" in r]
    out = {}; rng = np.random.default_rng(seed)
    for cov in ("novelty", "chunk_lyap", "D", "lam"):
        x = np.array([r[cov] for r in rs], float); y = np.array([r[f"{B}:{metric}:lr"] for r in rs]); ok = np.isfinite(x) & np.isfinite(y)
        if ok.sum() < 8: continue
        rho = spearmanr(x[ok], y[ok])[0]; idx = np.where(ok)[0]
        bs = [spearmanr(x[ii], y[ii])[0] for ii in (rng.choice(idx, len(idx)) for _ in range(500))]
        out[cov] = (float(rho), float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5)), int(ok.sum()))
    return out


def difficulty_slope(rows, B="panda", metric="kl_rg"):
    """Within system: log ratio at levels 1, 3, 9 (same systems).  Returns median per level and the number of systems with all three valid."""
    by = {}
    for r in rows:
        if r["stratum"] == "chaotic" and r["split"] == "test" and r.get("valid_kl") and f"{B}:{metric}:lr" in r: by.setdefault(r["name"], {})[r["level"]] = (r[f"{B}:{metric}:lr"], r["chunk_lyap"])
    full = {n: d for n, d in by.items() if {1, 3, 9} <= set(d)}
    return dict(n_full=len(full), median_lr={lv: float(np.median([d[lv][0] for d in full.values()])) for lv in (1, 3, 9)} if full else None,
                median_chunk_lyap={lv: float(np.median([d[lv][1] for d in full.values()])) for lv in (1, 3, 9)} if full else None)


def report(out_dir, sel, log=print):
    res = load_results(out_dir); rows = system_table(res, sel)
    log(f"variant {pick_variant(sel)}   systems/sets with results: {len(res)}")
    for s in ("chaotic", "regular", "real"):
        for B in ("panda", "best_ctx", "knn_cw", "knn_md", "flat_v2"):
            for m in ("kl_rg", "psd_hel2", "w1", "dc_abs"):
                a = aggregate(rows, B, s, m)
                if a: log(f"  {s:8s} V vs {B:9s} {m:9s} n={a['n']:3d} win/loss/tie {a['win']}/{a['loss']}/{a['tie']}  sign p={a['sign_p']:.3f}  median log-ratio {a['med_lr']:+.2f}  CI [{a['ci'][0]:+.2f},{a['ci'][1]:+.2f}]")
    v = verdict(rows); log("VERDICT (pre-stated rules):", v)
    log("covariate intuition (Spearman rho [CI] n), V vs panda, kl_rg:", covariate_intuition(rows))
    log("difficulty slope (within system):", difficulty_slope(rows))
    return rows, v
