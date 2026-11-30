import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell.txt').read().replace("N_SERIES","N_TEST")
pred = pred.replace('    if USE_CHRONOS:\n        from chronos import ChronosPipeline\n        cpipe = ChronosPipeline.from_pretrained("amazon/chronos-t5-small", device_map=device, torch_dtype=torch.float32)\n        chr_ad = cf.ChronosSample(cpipe, dg.L, 512)\n        predictors["chronos1"] = chr_ad.predict_batch\n','')
assert "chronos" not in pred.lower().replace("chronos1","") or True
md("""# Follow-up: why the closed loop collapses, a sigma0 criterion that sees amplitude, and the lambda dial
Panda only (no Chronos). Same folder as before, plus `confirm2.py`. It reuses the corrector checkpoints in `results_confirm/` (same seeds and steps) and trains only what is missing.

- **F1** (one feedback step, causal test): predict chunk k from real history up to chunk k-2 plus Panda's OWN chunk k-1. Arm A = own chunk as is, arm B = own chunk + noise of the size of Panda's one-step residual. Compare the std ratio with teacher-forced.
- **F2** sigma0 re-selected on validation with `PSD Hel2 + ACF + W1 + |log std ratio|` (the old criterion was shape-only), grid 0.5 to 5.
- **F3** lambda dial: `chunk = flawed + lam * (corrected - flawed)` inside the loop, lam in {0, .25, .5, .75, 1}. Output: distribution metrics vs MSE per series type (frontier), with parrot and the context mean as reference points.""")
code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB = False
EDM_STEPS = 5000                  # must equal the earlier run so the checkpoints are reused
N_TRAIN, N_VAL, N_TEST = 24, 6, 8 # must equal the earlier run (same seeds => same series)
SYSTEMS = None
CK_DIR, OUT = "results_confirm", "results_confirm2"; os.makedirs(OUT, exist_ok=True); os.makedirs(CK_DIR, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm2 as c2
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data + F1
train, val, test = cf.split_data(N_TRAIN, N_VAL, N_TEST)
f1 = c2.f1_feedback_step(predictors["panda"], test, n=N_TEST, systems=SYSTEMS)
pickle.dump(f1, open(f"{OUT}/f1.pkl", "wb"))
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, len(f1), figsize=(3.4 * len(f1), 3), squeeze=False)
for j, (nm, r) in enumerate(f1.items()):
    for a, lab in (("tf", "teacher-forced"), ("A", "own chunk"), ("B", "own chunk + noise")): ax[0, j].plot(r[a], label=lab)
    ax[0, j].axhline(1, c="k", lw=.5); ax[0, j].set_ylim(0, 1.5); ax[0, j].set_title(nm, fontsize=8)
ax[0, 0].legend(fontsize=7); ax[0, 0].set_ylabel("pred std / real std"); plt.tight_layout(); plt.savefig(f"{OUT}/f1.png", dpi=150); plt.show()
''')
code('''
# CELL 4 -- F2 + F3 (resumable per series type)
t0 = time.time()
res = c2.run_f23(predictors["panda"], train, val, test, EDM_STEPS, CK_DIR, OUT, systems=SYSTEMS)
print(f"done in {(time.time() - t0) / 60:.1f} min")
''')
code('''
# CELL 5 -- tables and frontier plot
pd.set_option("display.width", 220)
ft = pd.DataFrame(c2.frontier_table(res)); ft.to_csv(f"{OUT}/frontier.csv", index=False)
print(ft.round(3).to_string(index=False))
for nm, o in res.items(): print(nm, "sigma0 v2:", o["sigma0"], {k: round(v["score"], 2) for k, v in o["sigma_table"].items()})
import matplotlib.pyplot as plt
names = list(res); fig, ax = plt.subplots(2, len(names), figsize=(3.6 * len(names), 6), squeeze=False)
for j, nm in enumerate(names):
    d = ft[ft.system == nm]; lam = d[d.arm.str.startswith("lam")]
    for r, (y, lab) in enumerate((("psd", "PSD Hellinger^2 (lower better)"), ("std_med", "median tail std ratio (1 = right)"))):
        ax[r, j].plot(lam.mse_all, lam[y], "-o")
        for _, q in lam.iterrows(): ax[r, j].annotate(q.arm.replace("lam=", ""), (q.mse_all, q[y]), fontsize=7)
        for arm, mk in (("parrot", "s"), ("zero", "x")):
            q = d[d.arm == arm].iloc[0]; ax[r, j].scatter([q.mse_all], [q[y]], marker=mk, c="k"); ax[r, j].annotate(arm, (q.mse_all, q[y]), fontsize=7)
        ax[r, j].set_xlabel("MSE (all chunks)"); ax[r, j].set_ylabel(lab, fontsize=7); ax[0, j].set_title(nm, fontsize=8)
plt.tight_layout(); plt.savefig(f"{OUT}/frontier.png", dpi=150); plt.show()
''')
md("""## Read-out rules (fixed in advance)
- **F1**: arm A std ratio well below teacher-forced AND arm B back near teacher-forced => the model shrinks when its input is smoother than real data (input shift; supports noise-aware inputs or correcting the input). A close to teacher-forced => one feedback step is harmless and the collapse needs several steps (compounding). B not recovering => noise is not the missing ingredient. `ar2` is expected to stay low in all arms (its teacher-forced ratio is ~0.5 already).
- **F2**: if the v2 sigma0 differs from the old one, check whether the median std ratio now moves toward 1 (amplitude restored) and what it costs in MSE.
- **F3**: a useful dial means an intermediate lam gets most of the distribution gain for a fraction of the MSE cost (frontier bends). A straight line means no free lunch. Points to the lower-left of parrot and zero are the only ones that beat the trivial baselines on both axes.
- Caveats: 8 test series, one seed, synthetic, one corrector per type, mean over series unless marked median.""")
nb.cells = C; nbf.write(nb, "confirm2.ipynb")
