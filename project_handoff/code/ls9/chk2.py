import numpy as np, suite as S
D="/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"
e=np.load(D+"l1/eval_T1.npz",allow_pickle=True); X=e["x"].astype(np.float32)
c=np.load(D+"lane_chaos/panda_chain_T1.npy"); print(c.shape, X.shape)
p=S.panda_batch(X[:32]); d=np.abs(p-c[:32,:128]).max(1); print(np.round(d,4))
# batch-size invariance and single-window
p1=np.concatenate([S.panda_batch(X[i:i+1]) for i in range(8)]); print("single vs batch", np.abs(p1-p[:8]).max())
# does c match a shifted/other window?
best=[int(np.argmin(np.abs(c[:, :128]-p[i]).max(1))) for i in range(8)]; print("nearest stored idx", best)
