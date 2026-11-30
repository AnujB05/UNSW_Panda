# CELL 1 -- config, unpack (same data and code as confirm9-11).  confirm12 reads confirm10's caches and confirm11's arms (read-only) and writes results_confirm12/.
import os, sys, time, pickle, json, zipfile, glob, subprocess, collections, itertools, math
import numpy as np, pandas as pd, torch
torch.set_grad_enabled(True)          # guard: earlier notebooks left autograd off globally
def _unzip(pattern, dest):
    found = False
    for z in sorted(glob.glob(pattern, recursive=True)):
        if not zipfile.is_zipfile(z): print("SKIPPED (not a valid zip, re-download):", z, os.path.getsize(z), "bytes"); continue
        with zipfile.ZipFile(z) as f: f.extractall(dest); print("unzipped", z); found = True
    return found
REQUIRED = ["confirm2", "confirm4", "confirm5", "confirm6", "confirm7", "confirm9", "confirm_nonchaos", "diag_nonchaos", "corrlib", "lhlib", "corrpanda", "readout9", "corr3"]
FORCE_UNZIP = False
_missing = [m for m in REQUIRED if not os.path.exists(m + ".py")]
if _missing or FORCE_UNZIP:
    print("extracting c9_code.zip (missing modules:", _missing, ")")
    if not (_unzip("/kaggle/input/**/c9_code.zip", ".") or _unzip("**/c9_code.zip", ".") or _unzip("c9_code.zip", ".")): raise FileNotFoundError("c9_code.zip not found: put it next to the notebook")
    _missing = [m for m in REQUIRED if not os.path.exists(m + ".py")]; assert not _missing, f"still missing after unzip: {_missing}"
if not os.path.exists("c9data/pool/pool_frozen.json"): _unzip("/kaggle/input/**/c9_data*.zip", "c9data") or _unzip("c9_data*.zip", "c9data")
if not os.path.exists("c9data/pool_dev/dev_meta.json"): _unzip("/kaggle/input/**/c9_data_D_dev.zip", "c9data") or _unzip("c9_data_D_dev.zip", "c9data")
if os.path.exists("code") and not os.path.exists("confirm9.py"): sys.path.insert(0, "code")
sys.path.insert(0, ".")
ROOT, OUT0, OUT_PREV, OUT = "c9data", "results_confirm10", "results_confirm11", "results_confirm12"; os.makedirs(OUT, exist_ok=True)
for _d in ("arms", "roll", "ck", "pw1"): os.makedirs(os.path.join(OUT, _d), exist_ok=True)
REF_DIRS = ["results_v3dev"]
DEV_SUBSET = 12                         # same 12 dev systems as confirm10/11 (their Panda rollouts and h4_iaaft bar are cached). Dev systems only; the test split is never touched.
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm9 as c9, confirm7 as c7, corrlib as cl, lhlib as lh
lh.register_extra_systems()
# ---------------------------------------------------------------- experiment configuration -------------------------------------------------
SEEDS = (0,)                  # first pass: one seed. Add 1 and 2 afterwards and re-run cells 7-9 (every cell is resumable); the earlier seed spread was D_stsp 0.21, D_H 0.024, kl 0.42.
STEPS = 12000                 # training steps per model (the original recipe). ~10 min per model on a CPU.
CTX_LENS = (32, 512)          # history length given to the corrector: 32 = deployed, 512 = the whole context
N_FAM = 1                     # number of families to train specialists for (the largest clusters that contain dev systems)
K_CLUST = 4                   # number of fingerprint clusters of the D=3 pretraining systems
MIN_FAM_TRAIN = 8             # a family needs at least this many pretraining systems (and >= 2 dev systems) to be trained
MANUAL_FAMILY = None          # optional override, e.g. dict(train=["Lorenz", ...], dev=[...]) built by hand from equation structure; None = fingerprint clustering
NS_MEAN = 16                  # posterior samples averaged for the "mean read-out" (pointwise column)
RUN = dict(A=True, B=True, C=True, D=True, E=True, F=True)
print("config ok | seeds", SEEDS, "| steps", STEPS, "| ctx lens", CTX_LENS, "| out", OUT, "| L,K,H,TAIL =", c9.L, c9.K, c9.H, c7.TAIL)
