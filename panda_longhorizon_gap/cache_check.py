# Direct test: why does the Panda cache differ? Inference only (<=250 windows).
import os, sys, zipfile, numpy as np
os.environ.setdefault("SUITE_THREADS", "1"); os.environ.setdefault("SUITE_OUT", "results_confirm13/cachecheck")
import suite as S
rng = np.random.default_rng(101); t = S.TYPES[0]
trl, val, ev = S.get_type(t, rng); Wt = S.cut(trl, S.NWIN_TRAIN, rng); xt, yt = S.norm_windows(Wt)
print("T1 train windows", xt.shape, flush=True)
z = zipfile.ZipFile("colab_bundle.zip"); n = [m for m in z.namelist() if m.endswith("pcache_T1_train_30000.npy")][0]
os.makedirs("cachecheck_tmp", exist_ok=True); z.extract(n, "cachecheck_tmp"); old = np.load(os.path.join("cachecheck_tmp", n))
new = np.load("results_confirm13/suite/pcache_T1_train_30000.npy")
def d(a, b): e = np.abs(a - b); return f"max {e.max():.4g} mean {e.mean():.4g}"
N = 250
b16 = S.panda_batch(xt[:16]); print("batch16 vs OLD  ", d(b16, old[:16]), flush=True); print("batch16 vs NEW  ", d(b16, new[:16]), flush=True)
b250 = S.panda_batch(xt[:N]); print("batch250 vs OLD ", d(b250, old[:N]), flush=True); print("batch250 vs NEW ", d(b250, new[:N]), flush=True)
print("batch16 vs batch250 (same windows)", d(b16, b250[:16]), flush=True)
b1 = np.concatenate([S.panda_batch(xt[i:i+1]) for i in range(8)]); print("batch1 vs batch250 (8 windows)", d(b1, b250[:8]), flush=True)
print("OLD vs NEW first 250", d(old[:N], new[:N]), flush=True)
print("READ: b16~b250 & matches NEW not OLD => windows/env changed since OLD; b16 differs from b250 => batch-size numerics; matches OLD => NEW run differed", flush=True)
