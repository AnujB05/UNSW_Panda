import sys; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, shutil, confirm_nonchaos as cf, confirm2 as c2, diag_nonchaos as dg
shutil.rmtree('/tmp/c2',ignore_errors=True)
def shrink(ctx):
    last=ctx[:,-dg.L:,:]; m=ctx.mean(1,keepdims=True); return (0.6*(last-m)+m).astype(np.float32)
tr,va,te=cf.split_data(6,2,3,types=["sine_noisy","lorenz_obs_noise"])
print(c2.f1_feedback_step(shrink,te,n=3)['sine_noisy']['A'][:3])
res=c2.run_f23(shrink,tr,va,te,30,'/tmp/c2','/tmp/c2',grid=(1.0,2.0),lams=(0,.5,1.))
print(len(c2.frontier_table(res)))
