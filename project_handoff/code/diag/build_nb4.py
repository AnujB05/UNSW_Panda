import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell.txt').read().replace("N_SERIES","N_TEST")
md("""# Follow-up 2: does feedback loss compound, and can the corrector repair `ar2`?
Panda only. Needs `confirm3.py` plus the earlier files and `results_confirm/` (corrector checkpoints). Same seeds and steps as before.
- **G1**: start the closed loop from real history at offsets k0 = 0, 6, 12 and roll m own chunks. If the std-ratio curves coincide as a function of m, the loss depends on the number of feedback steps (compounding). The per-step own-amplitude gain `g` tells whether `g^m` explains the decay.
- **G2**: `ar2` (and `sine_noisy` as a control) corrector variants on VALIDATION series: sigma0 in {3, 5, 8, 12, 20} x {default, noise_init, no history}. Diagnostic only; nothing is selected on test.""")
code('''
# CELL 1 -- config
import os, sys, time, pickle
import numpy as np, pandas as pd
sys.path.insert(0, ".")
USE_STUB = False
EDM_STEPS = 5000; N_TRAIN, N_VAL, N_TEST = 24, 6, 8
G2_SYSTEMS = ["ar2_stochastic_cycle", "sine_noisy"]
CK_DIR, OUT = "results_confirm", "results_confirm3"; os.makedirs(OUT, exist_ok=True); os.makedirs(CK_DIR, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm3 as c3
print("config ok")
''')
code(pred)
code('''
# CELL 3 -- data + G1 (cheap)
train, val, test = cf.split_data(N_TRAIN, N_VAL, N_TEST)
g1 = c3.g1_multistep(predictors["panda"], test, n=N_TEST)
pickle.dump(g1, open(f"{OUT}/g1.pkl", "wb"))
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, len(g1), figsize=(3.4 * len(g1), 3), squeeze=False)
for j, (nm, o) in enumerate(g1.items()):
    for k0, r in o.items(): ax[0, j].plot(range(1, len(r["ratio"]) + 1), r["ratio"], marker="o", ms=3, label=f"start chunk {k0}")
    ax[0, j].axhline(1, c="k", lw=.5); ax[0, j].set_ylim(0, 1.5); ax[0, j].set_title(nm, fontsize=8); ax[0, j].set_xlabel("own chunks fed back (m)")
ax[0, 0].legend(fontsize=7); ax[0, 0].set_ylabel("pred std / real std"); plt.tight_layout(); plt.savefig(f"{OUT}/g1.png", dpi=150); plt.show()
''')
code('''
# CELL 4 -- G2 corrector variants on validation (ar2 + control)
g2 = {}
for nm in G2_SYSTEMS:
    path = f"{OUT}/g2_{nm}.pkl"
    if os.path.exists(path): g2[nm] = pickle.load(open(path, "rb")); print(nm, "loaded"); continue
    print("G2", nm)
    cor = cf.train_corrector(train[nm], EDM_STEPS, ck_path=f"{CK_DIR}/edm_{nm}_{EDM_STEPS}.pt")
    g2[nm] = c3.g2_ar2_variants(cor, predictors["panda"], val[nm])
    pickle.dump(g2[nm], open(path, "wb"))
rows = [dict(system=nm, **r) for nm, rs in g2.items() for r in rs]
df = pd.DataFrame(rows); df.to_csv(f"{OUT}/g2.csv", index=False); print(df.round(3).to_string(index=False))
''')
md("""## Read-out rules (fixed in advance)
- **G1**: curves for k0 = 0, 6, 12 coincide and decay geometrically (`g^m`) => compounding feedback loss, independent of absolute time. Curves differ => the loss depends on position/history (not a pure per-step gain). `sine_clean` should stay near 1, `ar2` should fall at m=1.
- **G2**: amplitude is restored if the median std ratio reaches ~0.7 or more with W1 falling toward ~0.2 on `ar2`. If only `noise_init` helps => the flat start chunk is the problem. If only `no_hist` helps => history conditioning feeds the collapse back. If nothing helps at sigma0 up to 20 => the corrector as built cannot create amplitude when the base output is flat (needs a different conditioning or a gate that bypasses Panda's chunk).
- Caveats: 8 test series for G1 and 6 validation series for G2, one seed, synthetic, one corrector per type.""")
nb.cells = C; nbf.write(nb, "confirm3.ipynb")
