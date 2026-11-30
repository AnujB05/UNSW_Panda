import sys; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, shutil, os, time, pandas as pd
import corrlib as cl, lhlib as lh, confirm_nonchaos as cf, diag_nonchaos as dg, confirm7 as c7, confirm8 as c8
shutil.rmtree('/tmp/c8',ignore_errors=True); os.makedirs('/tmp/c8')
def shrink(ctx):
    last=ctx[:,-dg.L:,:]; m=ctx.mean(1,keepdims=True); return (0.6*(last-m)+m).astype(np.float32)
lh.register_extra_systems(); nm='lorenz63'
tr={nm:cl.simulate(nm,6,dg.NSTEP,100)}; va={nm:cl.simulate(nm,2,dg.NSTEP,200)}; te={nm:cl.simulate(nm,3,dg.NSTEP,0)}
c7.run_system(nm,shrink,tr,va,te,40,'/tmp/c8','/tmp/c8',None,dt=0.01,lam=0.9,log=lambda *a:None)
t0=time.time(); A={nm:c8.run_efficiency(nm,shrink,tr,va,te,40,'/tmp/c8','/tmp/c8','/tmp/c8',sizes=(1,3),dt=0.01,lam=0.9)}; print('A',time.time()-t0)
r,p=c8.eff_table(A); print(pd.DataFrame(r).round(2).head(8).to_string()); print(pd.DataFrame(p).round(2).head(4).to_string())
t0=time.time(); B={nm:c8.run_base(nm,shrink,tr,va,te,40,'/tmp/c8','/tmp/c8',dt=0.01,lam=0.9)}; print('B',time.time()-t0)
r,p=c8.base_table(B); print(pd.DataFrame(r).round(2).to_string()); print(pd.DataFrame(p).round(2).iloc[:,:6].to_string())
t0=time.time(); C={nm:c8.run_fair(nm,shrink,tr,va,te,50,'/tmp/c8','/tmp/c8','/tmp/c8',seeds=(0,1),dt=0.01,lam=0.9)}; print('C',time.time()-t0)
r,p=c8.fair_table(C); print(pd.DataFrame(p).round(2).iloc[:,:6].to_string())
# D
n96=c8.register_l96(); print(n96, lh.lyap_benettin(n96,n_ic=2,T_time=40))
tr[n96]=cl.simulate(n96,4,dg.NSTEP,100); va[n96]=cl.simulate(n96,2,dg.NSTEP,200); te[n96]=cl.simulate(n96,3,dg.NSTEP,0); print(te[n96].shape)
t0=time.time(); o=c7.run_system(n96,shrink,tr,va,te,40,'/tmp/c8','/tmp/c8',None,dt=0.02,lam=1.0); print('D',time.time()-t0)
print(c7.validity(n96,te[n96],tr[n96],dt=0.02,lam=1.0,log=lambda *a:None).keys())
