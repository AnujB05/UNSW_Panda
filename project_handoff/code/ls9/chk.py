import numpy as np, os, time
import suite as S
e=np.load("/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/l1/eval_T1.npz",allow_pickle=True)
x=e["x"][:16].astype(np.float32); t=time.time(); p=S.panda_batch(x); print("time",time.time()-t)
c=np.load("/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/lane_chaos/panda_chain_T1.npy")[:16,:128]
print("max abs diff vs stored Panda chunk1:", np.abs(p-c).max(), "mean", np.abs(p-c).mean(), "scale", np.abs(c).mean())
