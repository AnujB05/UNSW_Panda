# CELL 1 -- config, unpack (same data and code as confirm9-12).  confirm13 reads confirm10's caches and confirm12's arms (read-only) and writes results_confirm13/.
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
ROOT, OUT0, OUT_PREV, OUT = "c9data", "results_confirm10", "results_confirm12", "results_confirm13"; os.makedirs(OUT, exist_ok=True)
for _d in ("arms", "roll", "ck", "pw"): os.makedirs(os.path.join(OUT, _d), exist_ok=True)
REF_DIRS = ["results_v3dev"]
DEV_SUBSET = 12                         # same 12 dev systems as confirm10/11 (their Panda rollouts and h4_iaaft bar are cached). Dev systems only; the test split is never touched.
import diag_nonchaos as dg, confirm_nonchaos as cf, confirm9 as c9, confirm7 as c7, corrlib as cl, lhlib as lh
lh.register_extra_systems()
# ---------------------------------------------------------------- the v4 library (written next to the notebook so the notebook is self-contained)
V4LIB_SRC = r'''__V4__'''
if (not os.path.exists("v4lib.py")) or os.environ.get("FORCE_V4LIB", "") == "1": open("v4lib.py", "w").write(V4LIB_SRC)
import v4lib as v4
# ---------------------------------------------------------------- experiment configuration -------------------------------------------------
STEPS = 3000                  # training steps per model (bs 128). The laptop measured ~0.53 s/step for the 0.57M-parameter net (4 logical CPUs): this notebook therefore uses a smaller net (d=96, 3 layers) and 3000 steps (~10-15 min per model). The aborted 12000-step run of the larger net still had a falling loss (0.367 at step 2000, 0.322 at step 4000): read null results as possibly UNDER-TRAINED.
V4_D, V4_LAYERS = 96, 3       # transformer width / depth (~0.27M parameters)
SEED = 0
NS = 8                        # posterior samples per (series, window) for CRPS and the mean read-out (8 on the slow laptop; CRPS uses the fair estimator, the mean read-out is noisier than with 16)
EVAL_K = (1, 16)           # chunk index of the pointwise test: context = TRUE history ending before chunk k (isolates conditional skill from rollout drift); k = 1 is the only place the cached Panda forecast is valid
HZ = (16, 32, 64, 128)        # horizons (steps into the 128-step chunk) at which CRPS / MAE are read
KEEPS = (32, 128, 512)        # visible context length for the history-length test
VARIANTS = {                  # name -> (whiten, forecast sources, training data)
    "L1ch": (False, dict(none=1.0), "chaos"),                 # L1: full-context generator, no forecast
    "L2ch": (False, None, "chaos"),                           # L2: + forecast conditioning (zoo), default mixture
    "L3ch": (True, None, "chaos"),                            # L3: + spectral pre-whitening
    "L2mx": (False, None, "mixed"),                           # L2 trained on chaos + synthetic non-chaotic series
}
MIX_W = (0.7, 0.3)            # chaotic : synthetic non-chaotic weight in the "mixed" bank
N_SYNTH = 400
RUN = dict(T=True, P=True, R=True, E=True)
print("config ok | steps", STEPS, "| v4", V4_D, V4_LAYERS, "| variants", list(VARIANTS), "| out", OUT, "| L,K =", c9.L, c9.K)
