import os, numpy as np, pandas as pd, torch
os.environ.setdefault("SUITE_OUT","/home/claude/ls21/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls21_run as J, ls18_run as U, ls8b_lib as L, ls10_run as R, ls11_run as R11, ls19_run as W19
from scipy.optimize import nnls
C18=J.C18; C19=J.C19; CK=J.CK; names=J.names; rows=[]
for dn in ("electricity","traffic","solar"):
    f=CK+f"ctrl_{dn}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); continue
    x,y,grp,Pc,ex=R.load_group(dn); ch=R11.chains(dn,x); xt,yt,_=U.raw_windows(dn,0,0.7,40)
    mt={"panda":np.load(C18+f"tr_{dn}_B1_panda.npy"),"ridge":np.load(C18+f"tr_{dn}_B3_ridge.npy"),"net":np.load(C18+f"tr_{dn}_B4_s0.npy"),"seas":R.seas768(xt.astype(np.float64))}
    me={"panda":Pc,"ridge":ch["B3_ridge"],"net":ch["B4_s0"],"seas":ch["B2_seasonal"]}
    W0=np.zeros((6,4))
    for j in range(6):
        A=np.stack([mt[k][:,128*j:128*(j+1)].reshape(-1) for k in names],1).astype(np.float64); b=yt[:,128*j:128*(j+1)].reshape(-1).astype(np.float64); w,_=nnls(A,b); W0[j]=w/max(w.sum(),1e-9)
    Ft=torch.tensor(np.stack([mt[k][:,:768] for k in names],-1),dtype=torch.float32); Yt=torch.tensor(yt,dtype=torch.float32)
    lg=torch.tensor(np.log(np.clip(W0,1e-4,1)),dtype=torch.float32,requires_grad=True); opt=torch.optim.Adam([lg],lr=0.05)
    for s in range(300):
        opt.zero_grad(); T=(Ft*torch.softmax(lg,-1).repeat_interleave(128,0)[None]).sum(-1); l=(T-Yt).abs().mean(); l.backward(); opt.step()
    w=torch.softmax(lg,-1).detach().repeat_interleave(128,0).numpy(); Fe=np.stack([me[k][:,:768] for k in names],-1); Te=(Fe*w[None]).sum(-1).astype(np.float64)
    Cc=L.comps_from_ctx(x.astype(np.float64)); P=L.arm_projection(Te[:,384:],Cc,Cc,"000a").astype(np.float64); x64=x.astype(np.float64); y64=y.astype(np.float64); r=[]
    for b,key in W19.BASES:
        R.add(r,dn,b,"L1STACK",0,Te,y64,x64,grp); R.add(r,dn,b,"L1STACK_OURS",0.4,np.concatenate([Te[:,:384],0.6*Te[:,384:]+0.4*P],1),y64,x64,grp)
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); print(dn,"done",flush=True)
pd.DataFrame(rows).to_csv(J.OUT+"ls21_control_rows.csv",index=False)
