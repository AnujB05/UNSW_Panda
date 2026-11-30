import numpy as np, time, torch, sys
sys.path.insert(0,'.')
import corrlib as cl, v4lib as v
torch.set_num_threads(2)
names=["lorenz63","rossler","thomas","halvorsen"]
def get(n,seed,ntr):
    X=cl.simulate(n,ntr,4096,seed); return np.concatenate([X[:,:,c:c+1] for c in range(X.shape[2])],0)
tr=np.concatenate([get(n,0,8) for n in names if n in cl.SYSTEMS],0); te=np.concatenate([get(n,77,3) for n in names if n in cl.SYSTEMS],0)
print('train',tr.shape,'test',te.shape,flush=True)
bank=cl.Windows(tr,128,512,128,6)
m=v.V4(whiten=False,probs=dict(none=1.0),d=96,layers=3); t=time.time(); m.fit(bank,steps=3000,bs=128,log_every=1000); print('fit',time.time()-t,flush=True)
def ev(m,te,fc=False):
    W=cl.Windows(te,128,512,128,6); b=W.sample(120,np.random.default_rng(1)); h=b['hist'][...,0]; c=b['chunk'][...,0]
    S=m.sample(h,None,n=8,seed=1); Ss=m.sample(np.roll(h,1,0),None,n=8,seed=1); sur=np.stack([np.roll(c,3,0)]*1)
    for hh in (16,32,128):
        print(f"h{hh}: crps true-ctx {v.crps_fair(S[:,:,:hh],c[:,:hh]).mean():.3f} shuffled-ctx {v.crps_fair(Ss[:,:,:hh],c[:,:hh]).mean():.3f} hold {np.abs(v.fc_hold(h)[:,:hh]-c[:,:hh]).mean():.3f} ar {np.abs(v.fc_ar(h)[:,:hh]-c[:,:hh]).mean():.3f}",flush=True)
ev(m,te)
