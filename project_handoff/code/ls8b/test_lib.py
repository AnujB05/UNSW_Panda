import numpy as np, sys
sys.path.insert(0, "/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap")
import ls8b_lib as L, dn_l1_common as KK
D = "/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"
z = np.load(D + "l1/eval_T1.npz", allow_pickle=True); x, y, Pb = z["x"][:40].astype(np.float64), z["y"][:40].astype(np.float64), z["Pb"][:40].astype(np.float64); R = Pb[:, 384:]
ref = np.stack([KK.project2(R[i], x[i], None, 40) for i in range(40)])
Cc = L.comps_from_ctx(x); p3 = L.project3(R, Cc["tq"], Cc["amp"]); print("project3 vs project2 max abs diff", np.abs(p3 - ref).max())
Cc = L.comps_from_ctx(x); Co = L.comps_from_tail(y[:, 384:]); a0 = L.arm_projection(R, Cc, Co, "000a"); print("factor arm 000a vs project2 mean abs diff", np.abs(a0 - ref).mean(), " (tolerance: periodogram-power vs tq-std scale)")
por = np.stack([KK.project2(R[i], y[i, 384:], None, 40) for i in range(40)]); a1 = L.arm_projection(R, Cc, Co, "111c"); print("all-oracle-exact vs project2(oracle ctx) mean abs diff", np.abs(a1 - por).mean())
# metrics vs gap_check reference implementation
from scipy.signal import welch; from scipy.stats import wasserstein_distance
A = np.concatenate([Pb[:, :384], R], 1); m = L.metrics(A, y)
psd = np.array([np.abs(np.clip(np.log10((welch(A[i, 336:], nperseg=128, noverlap=64)[1][1:] + 1e-6) / (welch(y[i, 336:], nperseg=128, noverlap=64)[1][1:] + 1e-6)), -4, 4)).mean() for i in range(40)]); wd = np.array([wasserstein_distance(A[i, 336:], y[i, 336:]) for i in range(40)])
print("psd diff", np.abs(m["psd"] - psd).max(), "marg diff", np.abs(m["marg"] - wd).max())
