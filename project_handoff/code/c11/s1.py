# CELL 1 -- config, unpack (same data as confirm9/confirm10).  confirm11 is a CONTINUATION of confirm10: it reads confirm10's cached results and writes its own.
import os, sys, time, pickle, json, zipfile, glob, subprocess, collections
import numpy as np, pandas as pd, torch
torch.set_grad_enabled(True)          # guard: earlier notebooks left autograd off globally
def _unzip(pattern, dest):
    found = False
    for z in sorted(glob.glob(pattern, recursive=True)):
        if not zipfile.is_zipfile(z): print("SKIPPED (not a valid zip, re-download):", z, os.path.getsize(z), "bytes"); continue
        with zipfile.ZipFile(z) as f: f.extractall(dest); print("unzipped", z); found = True
    return found
REQUIRED = ["confirm2", "confirm4", "confirm5", "confirm6", "confirm7", "confirm9", "confirm_nonchaos", "diag_nonchaos", "corrlib", "lhlib", "corrpanda", "readout9", "corr3"]
FORCE_UNZIP = False                      # True = overwrite the local .py files with the ones in c9_code.zip
_missing = [m for m in REQUIRED if not os.path.exists(m + ".py")]
if _missing or FORCE_UNZIP:
    print("extracting c9_code.zip (missing modules:", _missing, ")")
    if not (_unzip("/kaggle/input/**/c9_code.zip", ".") or _unzip("**/c9_code.zip", ".") or _unzip("c9_code.zip", ".")): raise FileNotFoundError("c9_code.zip not found: put it next to the notebook")
    _missing = [m for m in REQUIRED if not os.path.exists(m + ".py")]; assert not _missing, f"still missing after unzip: {_missing}"
if not os.path.exists("c9data/pool/pool_frozen.json"): _unzip("/kaggle/input/**/c9_data*.zip", "c9data") or _unzip("c9_data*.zip", "c9data")
if not os.path.exists("c9data/pool_dev/dev_meta.json"): _unzip("/kaggle/input/**/c9_data_D_dev.zip", "c9data") or _unzip("c9_data_D_dev.zip", "c9data")
if os.path.exists("code") and not os.path.exists("confirm9.py"): sys.path.insert(0, "code")
sys.path.insert(0, ".")
USE_STUB = False
ROOT, OUT0, OUT = "c9data", "results_confirm10", "results_confirm11"; os.makedirs(OUT, exist_ok=True)   # OUT0 = confirm10 results (read-only here)
for _d in ("arms", "roll", "ck"): os.makedirs(os.path.join(OUT, _d), exist_ok=True)
REF_DIRS = ["results_v3dev"]            # stored rollouts roll_v2_<name>.npy / roll_acal_<name>.npy from the V3 cells (reference arms; skipped if absent)
SEL_PKL = "results_confirm9_chaotic/sel.pkl"   # only used to get the kNN key length
DEV_SUBSET = 12                         # first pass: 12 dev systems (evenly spaced). Set None for all dev systems.
N_SEEDS = 3                             # seeds for stochastic baselines (IAAFT)
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm9 as c9, confirm7 as c7, corrlib as cl, lhlib as lh
lh.register_extra_systems()
# ---- run switches (a section that is False is skipped; every section is resumable, so re-running the cell continues where it stopped) ----
RUN = dict(S1=True, S2=True, S3=True, S4a=True, S4b=True, S5=True)
CK_PRETRAIN = "ck9/edm9_chaotic_12000.pt"       # the 12000-step pretrained corrector of confirm9 (= `cor`); if absent, S3-S4 train it first (needs the bank; same recipe)
TRAIN_STEPS = 12000                              # pretraining steps for the S4a controls / augmented model (same as the original)
CLFT_STEPS, CLFT_LAMS = 1500, (0.1, 1.0)         # S4b: closed-loop fine-tune steps and spectral-loss weights
NVAR_MAX_SYS = None                              # S5: limit the number of systems (None = all 12) if time is short
print("config ok; out dir", OUT, "| L,K,H,TAIL =", c9.L, c9.K, c9.H, c7.TAIL)
