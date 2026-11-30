import sys; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, shutil, time
import corrlib as cl, lhlib as lh, confirm_nonchaos as cf, diag_nonchaos as dg, confirm7 as c7
# 1. signature sanity: depth-1/2 of a straight line and Chen consistency
p=np.cumsum(np.random.default_rng(0).normal(size=(3,20,2)),1)
full=c7._sig3(p); a=c7._sig3(p[:,:11]); print('sig dims',full.shape)
# 2. validity on known systems (no forecaster)
tr,va,te=cf.split_data(6,2,4,types=["sine_noisy","ar2_stochastic_cycle","lorenz_obs_noise","quasi_periodic"])
for nm in ["lorenz63"]:
    tr[nm]=cl.simulate(nm,6,dg.NSTEP,100); te[nm]=cl.simulate(nm,4,dg.NSTEP,0)
lh.register_extra_systems()
t0=time.time()
V={}
for nm in te:
    dt=cl.parse_system(nm)[1] if nm=="lorenz63" else None
    V[nm]=c7.validity(nm,te[nm],tr[nm],dt=dt,lam=0.9 if nm=="lorenz63" else None)
print('validity time',time.time()-t0)
for r in c7.validity_table(V):
    if r['metric'] in('kl_rg','sig_mmd','dc_ratio','irrev','sf_half','psd_hel2'): print(f"{r['system']:20s}{r['metric']:9s} floor {r['floor']:.3f} iaaft {r['iaaft_real']:.3f} ar {r['ar_real']:.3f}  sep {r['iaaft_over_floor']:.1f}/{r['ar_over_floor']:.1f}")
