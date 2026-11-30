import sys; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, time, shutil, confirm_nonchaos as cf, diag_nonchaos as dg
shutil.rmtree('/tmp/cf_test',ignore_errors=True)
def shrink(ctx):
    last=ctx[:,-dg.L:,:]; m=ctx.mean(1,keepdims=True); return (0.6*(last-m)+m).astype(np.float32)
tr,va,te=cf.split_data(n_train=6,n_val=2,n_test=3,types=["sine_noisy","lorenz_obs_noise"])
t0=time.time()
e1=cf.e1_teacher_vs_closed(shrink,te,n=3)
res=cf.run_e3({"panda":shrink,"chronos1":shrink},tr,va,te,steps=40,out_dir='/tmp/cf_test',grid=(1.0,2.0),corrector_on=("panda","chronos1"))
rows,pair=cf.e3_table(res)
print(pair[0]); print(len(rows), time.time()-t0)
print([v for v in cf.verdict2([dict(system=r['system'],arm=r['arm'],std_ratio=r['std_ratio'],psd_hel2=r['psd_hel2']) for r in rows])][:3])
