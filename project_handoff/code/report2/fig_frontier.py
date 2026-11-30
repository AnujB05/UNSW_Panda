import numpy as np, pandas as pd, re, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = pd.read_csv("/home/claude/ls8c/out/ls8c_rows.csv", low_memory=False); R["uid"] = R.dataset.astype(str) + "|" + R.series.astype(str)
GM = lambda v: float(np.exp(np.log(np.clip(np.asarray(v, float), 1e-6, 1e6)).mean()))
def rat(t, arm):
    g = R[(R.type == t) & (R.arm == arm) & ~R.dataset.str.startswith("stop_")].set_index("uid"); b = R[(R.type == t) & (R.arm == "BASE") & ~R.dataset.str.startswith("stop_")].set_index("uid"); u = g.index.intersection(b.index)
    r = {m: GM(g.loc[u, m].values / (b.loc[u, m].values + 1e-9)) for m in ("mae720", "psd", "marg")}; return r["mae720"] - 1, np.sqrt(r["psd"] * r["marg"])
fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.5), sharey=False)
names = {"C": "Chaotic (42 systems)", "E": "ETT (28 series)", "W": "Weather (21 series)"}
for a, t in zip(ax, "CEW"):
    al = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]; pts = [(0, 1.0)] + [rat(t, f"BLEND8_{x}") for x in al]
    a.plot([p[0] for p in pts], [p[1] for p in pts], "-o", color="#1f77b4", ms=3, lw=1.2, label="blend of regression and projection tails")
    ls = [0.06, 0.1, 0.3, 1.0, 3.0, 10.0]; pp = [rat(t, f"PROXR_{x}") for x in [0.03, 0.06, 0.1, 0.2, 0.3, 1.0, 3.0, 10.0]]
    a.plot([p[0] for p in pp], [p[1] for p in pp], "--s", mfc="white", color="#d95f02", ms=3.2, lw=1.0, label="proximal operator" + (" (not converged)" if t == "C" else ""))
    a.set_title(names[t], fontsize=8); a.set_xlabel("MAE cost at h=720 (ratio $-$ 1)", fontsize=7); a.tick_params(labelsize=6.5); a.grid(alpha=0.25, lw=0.5)
    for s in ("top", "right"): a.spines[s].set_visible(False)
ax[0].set_ylabel("distribution error Q (ratio to base, lower = better)", fontsize=7); ax[0].legend(fontsize=5.8, frameon=False, loc="upper right")
plt.tight_layout(pad=0.6); plt.savefig("fig_frontier.pdf"); print("ok")
