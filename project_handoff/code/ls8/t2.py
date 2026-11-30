import numpy as np, ls8_ops as O, time
exec(open("test_ops.py").read().split("Z0 =")[0])
for steps, lr in ((300,0.02),(300,0.05),(1000,0.02),(1000,0.05),(2000,0.05),(3000,0.05)):
    t0=time.time(); Z,d=O.dpopt(R,X,tq,ls,1,steps=steps,lr=lr,return_diag=True); print(steps,lr,{k:round(v,3) for k,v in d.items()},"mae2R",np.abs(Z-R).mean().round(3),f"{time.time()-t0:.1f}s")
