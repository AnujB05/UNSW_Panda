import sys; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, corrlib as cl, lhlib as lh, diag_nonchaos as dg, confirm6 as c6, confirm7 as c7, diag9
lh.register_extra_systems(); nm='lorenz63'
def shrink(ctx):
    last=ctx[:,-dg.L:,:]; m=ctx.mean(1,keepdims=True); return (0.9*(last-m)+m).astype(np.float32)
tr=cl.simulate(nm,6,dg.NSTEP,100); te=cl.simulate(nm,4,dg.NSTEP,0)
ctx,fut=cl.make_test_set(te,dg.K,dg.L); print(ctx.shape,fut.shape)
K,L,H=dg.K,dg.L,32
arms={'panda':cl.closed_loop(shrink,ctx,K,L,h_len=H),'ar':c6.ar_rollout(ctx,K*L)}
knn=cl.KNNAnalog(3,L).fit(cl.Windows(tr,L,H,128,6)); arms['knn']=cl.closed_loop(knn.predict_batch,ctx,K,L,h_len=H)
full=np.concatenate([ctx,fut],1)
res=diag9.run_all(arms,fut,shrink,tr,full)
diag9.report(res)
