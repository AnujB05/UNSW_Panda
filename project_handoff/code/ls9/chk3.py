import numpy as np, suite as S
D="/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"
e=np.load(D+"l1/eval_T1.npz",allow_pickle=True); X=e["x"].astype(np.float32); Y=e["y"][:,:128]
c=np.load(D+"lane_chaos/panda_chain_T1.npy")[:,:128]; p=S.panda_batch(X)
m=lambda P: np.abs(P-Y).mean(1)
print("MAE chunk1 vs truth: stored %.4f cloud %.4f | per-window corr %.3f"%(m(c).mean(), m(p).mean(), np.corrcoef(m(c),m(p))[0,1]))
print("ratio gm", float(np.exp(np.log(m(p)/m(c)).mean())))
