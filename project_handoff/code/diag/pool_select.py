"""
pool_select.py -- phase 2: apply usefulness rules to the screened dysts pool, de-duplicate, split by whole systems.

Usage: python pool_select.py POOLDIR [seed]
Writes POOLDIR/pool_selection.json, POOLDIR/pool_report.md, POOLDIR/pool_overview.png.

Usefulness rules (all thresholds are printed in the report; change them in RULES, not silently):
  valid      : integrated, finite, bounded (max |x - mean| / std <= 30), no collapsed channel, stationary-ish (half-vs-half mean shift <= 0.5 std,
               std ratio in [0.6, 1.6])
  autonomy   : autonomous, non-Hamiltonian, bounded coordinates (others go to the 'stress' stratum, never to pretraining)
  difficulty : chaotic candidates must have 0.5 <= chunk_lyap <= 10 (a 128-step chunk spans between half and ten Lyapunov times)
  class      : chaotic = db lambda >= 0.02 and 0-1 K > 0.5;  regular = db lambda < 0.02 and K < 0.3;  anything else = ambiguous (excluded)
  dedupe     : Ward clustering on a spectral/ACF/marginal signature; at most MAX_PER_CLUSTER systems per cluster, spread over chunk_lyap
  split      : by whole cluster (near-duplicates never straddle train and test), stratified by class
"""
import json, os, sys
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

RULES = dict(max_abs_over_std=30.0, half_dmean=0.5, half_stdratio=(0.6, 1.6), min_std_rel=1e-3, chunk_lyap=(0.5, 10.0), k_chaos=0.5, k_regular=0.3, lam_chaos=0.02,
             max_per_cluster=3, cluster_ratio=2.5, frac_test=0.25, frac_val=0.15)


def classify(r):
    if not r.get("ok"):
        return "reject:" + ("integration" if r.get("error") else "screen")
    if r["max_abs_over_std"] > RULES["max_abs_over_std"] or r["min_std_rel"] < RULES["min_std_rel"]:
        return "reject:unbounded_or_collapsed"
    if r["half_dmean"] > RULES["half_dmean"] or not (RULES["half_stdratio"][0] <= r["half_stdratio"] <= RULES["half_stdratio"][1]):
        return "reject:nonstationary"
    if r["nonautonomous"] or r["hamiltonian"] or r["unbounded"]:
        return "stress"
    lam, K = r["lam"], r["k01"]
    if lam >= RULES["lam_chaos"] and K > RULES["k_chaos"]:
        if not (RULES["chunk_lyap"][0] <= r["chunk_lyap"] <= RULES["chunk_lyap"][1]):
            return "reject:difficulty"
        return "chaotic"
    if lam < RULES["lam_chaos"] and K < RULES["k_regular"]:
        return "regular"
    return "ambiguous"


def main(pool, seed=0):
    rng = np.random.default_rng(seed)
    meta = {r["name"]: r for r in json.load(open(os.path.join(pool, "pool_meta.json")))}
    for r in meta.values():
        r["cls"] = classify(r)
    cand = [n for n, r in meta.items() if r["cls"] in ("chaotic", "regular")]
    sig = {n: np.load(os.path.join(pool, f"sys_{n}.npz"))["sig"] for n in cand}
    F = np.stack([np.concatenate([sig[n], [meta[n]["D"] - 3.0]]) for n in cand]); F = (F - F.mean(0)) / (F.std(0) + 1e-8)
    n_cl = max(2, int(round(len(cand) / RULES["cluster_ratio"])))
    cl = fcluster(linkage(F, "ward"), n_cl, "maxclust")
    for n, c in zip(cand, cl):
        meta[n]["cluster"] = int(c)
    keep = []
    for c in np.unique(cl):
        mem = sorted([n for n in cand if meta[n]["cluster"] == c], key=lambda n: meta[n]["chunk_lyap"])
        if len(mem) > RULES["max_per_cluster"]:
            idx = np.unique(np.linspace(0, len(mem) - 1, RULES["max_per_cluster"]).round().astype(int)); drop = [m for i, m in enumerate(mem) if i not in idx]
            for d in drop:
                meta[d]["cls"] = "dropped:duplicate"
            mem = [mem[i] for i in idx]
        keep += mem
    # split by whole cluster, stratified by class of the cluster majority
    clusters = {}
    for n in keep:
        clusters.setdefault(meta[n]["cluster"], []).append(n)
    split = {}
    for cls in ("chaotic", "regular"):
        cs = [c for c, m in clusters.items() if sum(meta[x]["cls"] == cls for x in m) >= len(m) / 2]
        rng.shuffle(cs); n_te = max(1, int(round(RULES["frac_test"] * len(cs)))); n_va = max(1, int(round(RULES["frac_val"] * len(cs))))
        for i, c in enumerate(cs):
            for x in clusters[c]:
                split[x] = "test" if i < n_te else ("val" if i < n_te + n_va else "pretrain")
    for n in keep:
        meta[n]["split"] = split[n]
    # novelty of held-out systems: nearest-neighbour distance (signature space) to the pretraining set, relative to pretrain-pretrain NN distance
    pre = [n for n in keep if meta[n]["split"] == "pretrain"]; Fi = {n: F[cand.index(n)] for n in keep}
    P = np.stack([Fi[n] for n in pre])
    dpp = np.sort(np.linalg.norm(P[:, None] - P[None], axis=-1), 1)[:, 1]
    ref = float(np.median(dpp))
    for n in keep:
        d = np.linalg.norm(P - Fi[n], axis=1); d = d[d > 0] if meta[n]["split"] == "pretrain" else d
        meta[n]["novelty"] = float(d.min() / ref)
    json.dump(dict(rules=RULES, systems=list(meta.values())), open(os.path.join(pool, "pool_selection.json"), "w"), indent=1)
    # report
    from collections import Counter
    c1 = Counter(r["cls"] for r in meta.values()); c2 = Counter((r["split"], r["cls"]) for r in meta.values() if "split" in r)
    lines = [f"# Pool report (seed {seed})", "", "## Rules", "```", json.dumps(RULES, indent=1), "```", "", "## Counts by outcome", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(c1.items())] + ["", "## Counts by split and class", ""] + [f"- {k}: {v}" for k, v in sorted(c2.items())]
    lines += ["", "## Held-out systems with novelty (1.0 = typical distance between pretraining systems)", "", "| system | split | class | D | chunk_lyap | ppp | k01 | novelty |", "|---|---|---|---|---|---|---|---|"]
    for n in sorted(keep, key=lambda n: (meta[n]["split"], meta[n]["novelty"])):
        r = meta[n]
        if r["split"] != "pretrain":
            lines.append(f"| {n} | {r['split']} | {r['cls']} | {r['D']} | {r['chunk_lyap']:.2f} | {r['ppp']:.0f} | {r['k01']:.2f} | {r['novelty']:.2f} |")
    lines += ["", "## Rejections", ""] + [f"- {n}: {r['cls']}" + (f" ({r.get('error','')})" if r.get("error") else "") for n, r in sorted(meta.items()) if r["cls"].startswith(("reject", "ambiguous"))]
    open(os.path.join(pool, "pool_report.md"), "w").write("\n".join(lines))
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
        col = {"pretrain": "#4c78a8", "val": "#f58518", "test": "#e45756"}
        for n in keep:
            r = meta[n]; ax[0].scatter(r["chunk_lyap"], r["ppp"], c=col[r["split"]], marker="o" if r["cls"] == "chaotic" else "s", s=22)
        ax[0].set_xscale("log"); ax[0].set_xlabel("Lyapunov times per 128-step chunk"); ax[0].set_ylabel("points per period"); ax[0].set_title("difficulty and sampling (square = regular)")
        U, S, Vt = np.linalg.svd(F - F.mean(0), full_matrices=False); Z = (F - F.mean(0)) @ Vt[:2].T
        for n in keep:
            z = Z[cand.index(n)]; ax[1].scatter(z[0], z[1], c=col[meta[n]["split"]], s=22)
        ax[1].set_title("signature space (PCA): blue pretrain, orange val, red test")
        ax[2].hist([meta[n]["novelty"] for n in keep if meta[n]["split"] != "pretrain"], bins=15); ax[2].set_title("novelty of held-out systems"); ax[2].set_xlabel("NN distance / typical pretrain NN distance")
        fig.tight_layout(); fig.savefig(os.path.join(pool, "pool_overview.png"), dpi=130)
    except Exception as e:  # noqa
        print("plot failed", e)
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0)
