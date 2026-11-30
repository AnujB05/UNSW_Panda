# CELL 3 -- load confirm10's cached results and confirm11's arms (no model calls) and define the shared accessors used by every section.
def load_ref(name, shape):
    out = {}
    for d in REF_DIRS:
        for nm in ("v2", "acal"):
            p = os.path.join(d, f"roll_{nm}_{name}.npy")
            if os.path.exists(p):
                a = np.load(p)
                if a.shape == shape: out[nm + "_ref"] = a
    return out
P0 = {}; R1 = {}; HY = {}
for r in dev:
    nm = r["name"]; p = os.path.join(OUT0, f"p0_{nm}.pkl")
    if not os.path.exists(p): print("MISSING P0 pickle (run confirm10 first):", p); continue
    P0[nm] = pickle.load(open(p, "rb"))
    test, judge = c9.load_arrays(r); ctx, fut = cl.make_test_set(test, c9.K, c9.L); n, _, D = ctx.shape; arms = {}
    for a in ("panda", "parrot", "iaaft"):
        q = os.path.join(OUT0, "p1", f"{a}_{nm}.npy")
        if os.path.exists(q): arms[a] = np.load(q)
    arms["hold"] = np.repeat(ctx[:, -1:, :], T_, 1).astype(np.float32)
    arms.update({k: _clean(v) for k, v in load_ref(nm, (n, T_, D)).items()})
    R1[nm] = dict(ctx=ctx, fut=fut, D=D, dt=r["dt"], lam=r["lam"], judge=judge, arms=arms, os_=c7.OneStep(judge))
    q = os.path.join(OUT0, "p1", f"hyb_{nm}.pkl")
    if os.path.exists(q): HY[nm] = pickle.load(open(q, "rb"))
    refs = []
    for i in range(len(fut)): cd, rad = corr_dim(fut[i, -TAIL_:]); refs.append((rad, cd))
    R1[nm]["refs"] = refs
names = [r["name"] for r in dev if r["name"] in R1 and r["name"] in P0 and {"panda", "iaaft"} <= set(R1[r["name"]]["arms"])]
print(f"systems with confirm10 caches: {len(names)} of {len(dev)} | with stored acal_ref: {sum('acal_ref' in R1[n]['arms'] for n in names)} | with hybrids: {sum(n in HY for n in names)}")
assert names, "no cached confirm10 results found: put results_confirm10/ next to this notebook (or run confirm10 first)"

# ---- one accessor for every arm in every source: P0 (confirm10 baselines), HY (hybrids), NEW (arms created in this notebook) ----
NEW = {}
def new_load():
    for d in (OUT_PREV, OUT):                                                    # confirm11's arms (nvar, ...) read-only, then this notebook's own arms
        for f in glob.glob(os.path.join(d, "arms", "*.pkl")):
            a, nm = os.path.basename(f)[:-4].split("__"); NEW[(a, nm)] = pickle.load(open(f, "rb"))
new_load()
def per_of(nm, arm):
    """dict metric -> array over series, or None."""
    if arm == "iaaft":                                                           # mean of the 3 seeds (per series)
        ps = [P0[nm]["per"][f"iaaft_s{s}"] for s in range(3) if f"iaaft_s{s}" in P0[nm]["per"]]
        return {k: np.nanmean([p[k] for p in ps], 0) for k in ps[0]} if ps else None
    if arm in P0[nm]["per"]: return P0[nm]["per"][arm]
    if nm in HY and arm in HY[nm]["per"]: return HY[nm]["per"][arm]
    return NEW.get((arm, nm))
def val(nm, arm, k):
    p = per_of(nm, arm)
    return float(np.nanmedian(p[k])) if (p is not None and k in p) else np.nan
def tabof(arms, k, nms=None):
    nms = nms or names; return pd.DataFrame({a: [val(n, a, k) for n in nms] for a in arms}, index=nms)
def eval_new(nm, arm, x, overwrite=False):
    """Evaluate a full rollout x [n,3584,D] with the SAME estimators as every other arm; cache the per-series metrics and the rollout."""
    f = os.path.join(OUT, "arms", f"{arm}__{nm}.pkl")
    if (not overwrite) and os.path.exists(f):
        NEW[(arm, nm)] = pickle.load(open(f, "rb")); return NEW[(arm, nm)]
    S = R1[nm]; x = _clean(x); np.save(os.path.join(OUT, "roll", f"{arm}__{nm}.npy"), x)
    per = eval_arm(x, S["fut"], S["ctx"], S["os_"], S["dt"], S["lam"], S["refs"])
    pickle.dump(per, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f); NEW[(arm, nm)] = per; return per
def rollout_of(nm, arm):
    S = R1[nm]
    if arm in S["arms"]: return S["arms"][arm]
    for d in (OUT, OUT_PREV):
        f = os.path.join(d, "roll", f"{arm}__{nm}.npy")
        if os.path.exists(f): return np.load(f)
    return None
def paired_tab(a, b, k, nms=None, B=4000, seed=0):
    """b vs a on metric k over systems where both exist: wins (b lower), n, Wilcoxon p, bootstrap CI of the median of (b - a)."""
    from scipy.stats import wilcoxon
    d = np.array([val(n, b, k) - val(n, a, k) for n in (nms or names)]); d = d[np.isfinite(d)]
    if len(d) == 0: return 0, 0, np.nan, (np.nan, np.nan), np.nan
    try: p = wilcoxon(d).pvalue if len(d) >= 6 and np.any(d != 0) else np.nan
    except Exception: p = np.nan
    rng = np.random.default_rng(seed); ci = np.percentile([np.median(rng.choice(d, len(d))) for _ in range(B)], [2.5, 97.5])
    return int((d < 0).sum()), len(d), p, (float(ci[0]), float(ci[1])), float(np.median(d))
print("accessors ready: val(system, arm, metric), tabof, eval_new, rollout_of, paired_tab")
