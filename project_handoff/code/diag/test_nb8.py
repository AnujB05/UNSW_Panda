import sys, os, nbformat, shutil
sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import matplotlib; matplotlib.use('Agg')
shutil.rmtree('/tmp/nbt8',ignore_errors=True); os.makedirs('/tmp/nbt8/results_confirm7'); os.makedirs('/tmp/nbt8/results_confirm'); os.chdir('/tmp/nbt8')
import numpy as np, corrlib as cl, lhlib as lh, confirm7 as c7, diag_nonchaos as dg
def shrink(ctx):
    last=ctx[:,-dg.L:,:]; m=ctx.mean(1,keepdims=True); return (0.6*(last-m)+m).astype(np.float32)
nm='lorenz63'; tr={nm:cl.simulate(nm,6,dg.NSTEP,100)}; va={nm:cl.simulate(nm,2,dg.NSTEP,200)}; te={nm:cl.simulate(nm,3,dg.NSTEP,0)}
c7.run_system(nm,shrink,tr,va,te,40,'results_confirm','results_confirm7',None,dt=0.01,lam=0.9,log=lambda *a:None)
nb=nbformat.read('/home/claude/diag/confirm8.ipynb',4); g={}
for i,c in enumerate(nb.cells):
    if c.cell_type!='code': continue
    s=c.source
    if i==1: s=(s.replace("USE_STUB = False","USE_STUB = True").replace("EDM_STEPS, STEPS_LONG = 5000, 12000","EDM_STEPS, STEPS_LONG = 40, 50").replace("SIZES = (1, 3, 6)","SIZES = (1, 3)")
        .replace("N_TRAIN, N_VAL, N_TEST = 24, 6, 8","N_TRAIN, N_VAL, N_TEST = 6, 2, 3").replace('CHAOS = ["lorenz63", "rossler", "halvorsen14"]','CHAOS = ["lorenz63"]').replace('EFF_SYSTEMS = CHAOS + ["lorenz_obs_noise", "quasi_periodic"]','EFF_SYSTEMS = CHAOS').replace('sys.path.insert(0, ".")',''))
    if i==3: s=s.replace('["lorenz_obs_noise", "quasi_periodic"] if t in EFF_SYSTEMS','[]')
    if i==5: s=s.replace('CHAOS + ["lorenz_obs_noise"]','CHAOS')
    print('--- cell',i,flush=True)
    try: exec(s,g)
    except Exception:
        import traceback; traceback.print_exc(); break
print('DONE')
