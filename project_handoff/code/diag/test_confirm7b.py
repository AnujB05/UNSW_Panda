import sys; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, shutil, time, pandas as pd
import corrlib as cl, lhlib as lh, confirm_nonchaos as cf, diag_nonchaos as dg, confirm7 as c7
shutil.rmtree('/tmp/c7',ignore_errors=True); import os; os.makedirs('/tmp/c7')
def shrink(ctx):
    last=ctx[:,-dg.L:,:]; m=ctx.mean(1,keepdims=True); return (0.6*(last-m)+m).astype(np.float32)
tr,va,te=cf.split_data(6,2,3,types=["sine_noisy"])
for nm in ["lorenz63"]:
    tr[nm]=cl.simulate(nm,6,dg.NSTEP,100); va[nm]=cl.simulate(nm,2,dg.NSTEP,200); te[nm]=cl.simulate(nm,3,dg.NSTEP,0)
R={}
for nm in te:
    dt=cl.parse_system(nm)[1] if nm=="lorenz63" else None
    t0=time.time(); R[nm]=c7.run_system(nm,shrink,tr,va,te,40,'/tmp/c7','/tmp/c7',None,dt=dt,lam=0.9 if dt else None); print(nm,'time',time.time()-t0)
rows,pair=c7.table(R); print(pd.DataFrame(rows).round(3).to_string()); print(pd.DataFrame(pair).round(2).head(6).to_string())
cor=__import__('confirm_nonchaos').train_corrector(tr['lorenz63'],40,'/tmp/c7/edm_lorenz63_40.pt')
print(list(c7.run_long('lorenz63',shrink,cor,R['lorenz63']['sel'],n=2,K_long=12,dt=0.0,lam=None).keys()))
lh.register_extra_systems()
for nm in ['halvorsen','halvorsen14']: print(nm, lh.lyap_benettin(nm,n_ic=2,T_time=60))
