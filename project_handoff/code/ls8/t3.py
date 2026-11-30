import sys, os, types, numpy as np
from scipy.signal import welch
from scipy.stats import wasserstein_distance
import dn_l1_common as KK
def metrics(P, Y):
    n = len(P); R = {"mae720": np.abs(P - Y).mean(1), "spread": P[:, 336:].std(1) / (Y[:, 336:].std(1) + 1e-6)}
    R["psd"] = np.array([np.abs(np.clip(np.log10((welch(P[i, 336:], nperseg=128, noverlap=64)[1][1:] + 1e-6) / (welch(Y[i, 336:], nperseg=128, noverlap=64)[1][1:] + 1e-6)), -4, 4)).mean() for i in range(n)])
    R["marg"] = np.array([wasserstein_distance(P[i, 336:], Y[i, 336:]) for i in range(n)]); return R
L5 = types.ModuleType("dn_ls5"); L5.KK = KK; L5.OUT = "/home/claude/ls8/out"; L5.G = types.SimpleNamespace(metrics=metrics); L5.M = types.SimpleNamespace(probes=lambda A, y: {"p_inc": np.ones(len(A)), "p_ac": np.ones(len(A))}); sys.modules["dn_ls5"] = L5
A7 = types.ModuleType("dn_ls7a"); A7.NMAX = 0; A7.BL = [0.0, 0.5, 1.0]; sys.modules["dn_ls7a"] = A7
import dn_ls8a as D
rng = np.random.default_rng(1)
def fake(dn, kind, ty, N=24):
    t = np.arange(768 + 512); Xf = np.stack([np.sin(2 * np.pi * t / rng.uniform(20, 120)) + 0.5 * rng.normal(size=len(t)) for _ in range(N)]); x = Xf[:, :512]; y = Xf[:, 512:512 + 768]
    Pb = np.concatenate([y[:, :384] * 0, np.stack([np.convolve(v, np.ones(24)/24, mode="same") * .8 for v in y[:, 384:]])], 1).astype(np.float32)
    PR = np.stack([KK.project2(Pb[i, 384:], x[i], None, 40) for i in range(N)]); return dict(dn=dn, ty=ty, x=x.astype(np.float32), y=y.astype(np.float32), Pb=Pb, PR=PR, grp=np.arange(N) % 6, kind=kind)
A7.entries = lambda: [fake("stop_C", "stop", "C"), fake("ETTh1", "test", "E")]
os.makedirs(L5.OUT, exist_ok=True); D.OUT = L5.OUT; D.CONVN = 12; D.main()
