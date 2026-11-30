import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def code(s): C.append(nbf.v4.new_code_cell(s.strip("\n")))
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip("\n")))
pred = open('/tmp/pred_cell_panda.txt').read().replace("N_SERIES", "N_TEST")
md("""# confirm9: zero-shot pretrained corrector pilot (Panda)
**Question.** Does ONE channel-independent corrector, pretrained once on a pool of dynamical systems, improve Panda's long closed-loop rollouts on systems it has never seen, and does it beat what a plain pretrain-library analog (kNN) or a context-only generator (parrot, AR, IAAFT) gets?

**Needs** (upload as Kaggle datasets or put beside the notebook): `c9_code.zip` (all `.py` files) and `c9_data.zip` (frozen pool: chaotic systems at three difficulty levels, regular systems, real series). Panda weights are fetched as in confirm8.

**Read this before looking at results.** Rules are in `readout9.py` and were fixed before any result existed. Known confounds, all visible in the design: the corrector is channel independent (cannot use cross-channel coupling), uses a pooled prior std (no per-system knowledge) and is NOT tuned for size or steps; equal tuning budget is applied to the two tunable arms (10 validation evaluations each: sigma0 for the corrector, key length for the kNN); parrot and AR(24) use fixed defaults; the judge model (for `dc_abs`) is fitted on other trajectories of the held-out system that no arm sees. Real series have no chaos label and only a handful of overlapping-free windows per series, so they give a sanity check, not a statistic. Held-out systems are held out by signature cluster, so near-duplicates never straddle the split; novelty (1.0 = typical distance between pretraining systems) is stored for every system.

**Decision outcomes** (pre-stated): GO / PARTIAL / NO-GO from `readout9.verdict`. Per-system covariates (novelty, chunk_lyap, D, lam) and the within-system difficulty slope are printed as intuition, not as decisions.""")
code('''
# CELL 1 -- config, unpack
import os, sys, time, pickle, json, zipfile, glob
import numpy as np, pandas as pd
def _unzip(pattern, dest):
    found = False
    for z in sorted(glob.glob(pattern, recursive=True)):
        if not zipfile.is_zipfile(z): print("SKIPPED (not a valid zip, re-download):", z, os.path.getsize(z), "bytes"); continue
        with zipfile.ZipFile(z) as f: f.extractall(dest); print("unzipped", z); found = True
    return found
if not os.path.exists("confirm9.py"): _unzip("/kaggle/input/**/c9_code.zip", ".") or _unzip("c9_code.zip", ".")
if not os.path.exists("c9data/pool/pool_frozen.json"): _unzip("/kaggle/input/**/c9_data*.zip", "c9data") or _unzip("c9_data*.zip", "c9data")
if os.path.exists("code") and not os.path.exists("confirm9.py"): sys.path.insert(0, "code")
sys.path.insert(0, ".")
USE_STUB = False
EDM_STEPS = 12000                    # not tuned; stated in the design note
BANK_STRATA = ("chaotic",)           # ("chaotic","regular") for the MIXED pretraining variant (run both; compare)
TIERS = ("L3",)                      # add "SWEEP" later (levels 1 and 9 on the test chaotic systems)
MAX_TEST_SYSTEMS = None              # e.g. 6 for a smoke test
N_TEST = 12
ROOT, OUT, CK = "c9data", f"results_confirm9_{'_'.join(BANK_STRATA)}", "ck9"
os.makedirs(OUT, exist_ok=True); os.makedirs(CK, exist_ok=True)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm9 as c9, readout9 as r9, corrlib as cl, lhlib as lh
lh.register_extra_systems()
print("config ok; out dir", OUT)
''')
code(pred)
code('''
# CELL 3 -- registry (frozen pool) and what is in it
import collections
reg = c9.build_registry(ROOT)
print(len(reg), "system-level entries")
print(pd.Series(collections.Counter((r["stratum"], r["split"], r["level"]) for r in reg)).sort_index().to_string())
bank = c9.pretrain_bank(reg, ROOT, strata=BANK_STRATA); print("pretrain bank (channels as separate series):", bank.shape)
val = c9.val_array(reg, ROOT); print("validation series (val systems, D=3, level 3):", val.shape)
frz = json.load(open(f"{ROOT}/pool/pool_frozen.json")); print("pool hash", frz["sha256"][:16])
''')
code('''
# CELL 4 -- pretrain the corrector ONCE (channel independent, D=1, pooled prior std). Checkpointed.
cor = c9.train_pretrain_corrector(bank, EDM_STEPS, ck_path=f"{CK}/edm9_{'_'.join(BANK_STRATA)}_{EDM_STEPS}.pt")
''')
code('''
# CELL 5 -- tuning on VALIDATION systems only: sigma0 grid (4 v1 + 6 v2) and kNN key_len grid (10), same score3, same data
sp = f"{OUT}/sel.pkl"
if os.path.exists(sp): sel = pickle.load(open(sp, "rb")); print("sel loaded")
else:
    sel = c9.select_all(predictors["panda"], cor, bank, val); pickle.dump(sel, open(sp, "wb"))
print("variant picked by validation:", r9.pick_variant(sel), "| panda val score3", round(sel["panda"], 2))
knn_cw = c9.fit_knn_cw(bank, sel["key"])
b3 = np.concatenate([np.load(r["path"])["X"][:12 if r["level"] == 3 else 6] for r in reg if r["split"] == "pretrain" and r["stratum"] in BANK_STRATA and r["D"] == 3])
knn_md = cl.KNNAnalog(3, c9.L, key_len=sel["key"]).fit(cl.Windows(b3.astype(np.float32), c9.L, c9.H, 128, 6)); print("knn libraries:", bank.shape, b3.shape)
''')
code('''
# CELL 6 -- run held-out systems (resumable per system and level).  Test = split "test" (chaotic, regular, real).  Each takes about (3 x 28 Panda calls + 5 cheap arms + metrics).
todo = [r for r in reg if r["split"] == "test" and (("L3" in TIERS and r["level"] in (3, 0)) or ("SWEEP" in TIERS and r["level"] in (1, 9)))]
if MAX_TEST_SYSTEMS: todo = todo[:MAX_TEST_SYSTEMS]
print(len(todo), "held-out sets"); t0 = time.time()
for i, r in enumerate(todo):
    c9.run_one(r, predictors["panda"], cor, sel, bank, knn_cw, knn_md, OUT)
    if i % 5 == 4: print(f"   [{i+1}/{len(todo)}] {(time.time()-t0)/60:.1f} min elapsed")
''')
code('''
# CELL 7 -- READ-OUT (pre-stated rules)
rows, verdict = r9.report(OUT, sel)
pd.DataFrame(rows).to_csv(f"{OUT}/c9_system_table.csv", index=False)
''')
code('''
# CELL 8 -- per-system table for intuition (V = corrector variant picked on validation; lr = log((kl_base+eps)/(kl_V+eps)), >0 = corrector better)
df = pd.DataFrame(rows)
cols = ["name", "stratum", "level", "D", "novelty", "chunk_lyap", "lam", "valid_kl", "panda:kl_rg:lr", "best_ctx", "best_ctx:kl_rg:lr", "knn_cw:kl_rg:lr", "knn_md:kl_rg:lr", "flat_v2:kl_rg:lr"]
print(df[[c for c in cols if c in df.columns]].sort_values(["stratum", "novelty"]).round(2).to_string(index=False))
''')
code('''
# CELL 9 -- no-training diagnostics on a few held-out chaotic systems (D1 contraction vs rho^k, D2 band energy, D3 memorisation)
import diag9
picks = [r for r in reg if r["split"] == "test" and r["stratum"] == "chaotic" and r["level"] == 3 and r["D"] == 3][:6]
for r in picks:
    te, ju = c9.load_arrays(r); ctx, fut = cl.make_test_set(te, c9.K, c9.L)
    arms = c9.arms_for(predictors["panda"], cor, sel, bank, knn_cw, knn_md, ctx)
    sub = {a: arms[a] for a in ("panda", "v1", "v2", "parrot", "ar", "knn_cw") if a in arms}
    res = diag9.run_all(sub, fut, predictors["panda"], b3[:, :, :], np.concatenate([ctx, fut], 1)); print("==", r["name"]); diag9.report(res)
''')
code('''
# CELL 10 -- bundle results
import shutil; shutil.make_archive("results_confirm9", "zip", OUT); print("zipped results_confirm9.zip")
''')
nb["cells"] = C
nbf.write(nb, "/home/claude/diag/confirm9.ipynb"); print("written", len(C), "cells")
