import numpy as np, time, torch, sys
sys.path.insert(0,'.')
import corrlib as cl, v4lib as v
X=cl.simulate("lorenz63",6,4096,0); X=np.concatenate([X[:,:,c:c+1] for c in range(3)],0); print(X.shape)
S=v.synth_bank(6,4096,1)
bank=v.MixBank([cl.Windows(X,128,512,128,6), cl.Windows(S,128,512,128,6)],[0.7,0.3])
b=bank.sample(8,np.random.default_rng(0)); print(b['hist'].shape,b['chunk'].shape)
for wh in (False,True):
    m=v.V4(whiten=wh,d=64,layers=2); print('params',m.n_params()); t=time.time(); m.fit(bank,steps=300,bs=64,log_every=100); print('fit s',time.time()-t)
    h=b['hist'][...,0]; c=b['chunk'][...,0]; fc=v.fc_ar(h)
    t=time.time(); sm=m.sample(h,fc,n=4,steps=10); print('sample',sm.shape,time.time()-t, np.isfinite(sm).all())
    print('crps', v.crps_fair(sm,c).mean(), 'hold mae',np.abs(v.fc_hold(h)-c).mean(),'ar mae',np.abs(fc-c).mean(), 'mean-sample mae',np.abs(sm.mean(0)-c).mean())
    sm0=m.sample(h,None,n=2,steps=10,keep=64); print('keep ok',sm0.shape)
