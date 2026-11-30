import os, sys, numpy as np, pandas as pd, torch, time
import ls22_run as Z
from ls22_run import *
C10="/home/claude/ls10/out/ck/"
def prep(dn,seed):
    g="ETT" if dn.startswith("ETT") else dn; x,y,grp,Pc,_=R.load_group(g); ch=R11.chains(g,x); mk=None
    if g=="ETT":
        mk=np.array([s.startswith(dn) for s in grp]); x,y,grp,Pc=x[mk],y[mk],grp[mk],Pc[mk]; ch={k:v[mk] for k,v in ch.items()}
    return g,mk,x,y,grp,Pc,ch
def l1fit(mt,yt,keys):
    W0=np.zeros((6,len(keys)))
    for j in range(6):
        A=np.stack([mt[k][:,128*j:128*(j+1)].reshape(-1) for k in keys],1).astype(np.float64); b=yt[:,128*j:128*(j+1)].reshape(-1).astype(np.float64); w,_=nnls(A,b); W0[j]=w/max(w.sum(),1e-9)
    Ft=torch.tensor(np.stack([mt[k][:,:768] for k in keys],-1),dtype=torch.float32); Yt=torch.tensor(yt,dtype=torch.float32)
    lg=torch.tensor(np.log(np.clip(W0,1e-4,1)),dtype=torch.float32,requires_grad=True); opt=torch.optim.Adam([lg],lr=0.05)
    for s in range(300):
        opt.zero_grad(); T=(Ft*torch.softmax(lg,-1).repeat_interleave(128,0)[None]).sum(-1); l=(T-Yt).abs().mean(); l.backward(); opt.step()
    return torch.softmax(lg,-1).detach().repeat_interleave(128,0).numpy()
def comb(me,w,keys,x64): Te=(np.stack([me[k][:,:768] for k in keys],-1)*w[None]).sum(-1).astype(np.float64); return Te
def mixproj(Te,Cc): return np.concatenate([Te[:,:384],0.6*Te[:,384:]+0.4*L.arm_projection(Te[:,384:],Cc,Cc,"000a").astype(np.float64)],1)
def run(dn,seed,ns):   # ns = net seed (0 = controls)
    f=CK+f"r23_{dn}_s{seed}_n{ns}.csv"
    if os.path.exists(f): return pd.read_csv(f)
    t0=time.time(); g,mk,x,y,grp,Pc,ch=prep(dn,seed); xt,yt=windows(dn,seed,"fit"); xv,yv=windows(dn,seed,"sel"); steps=U.make_steps(dn)
    mt=members(dn,seed,"fit",xt,steps); mv=members(dn,seed,"sel",xv,steps); me={"panda":Pc,"ridge":ch["B3_ridge"],"net":ch["B4_s0"],"seas":ch["B2_seasonal"]}
    if ns>0:
        t=R.ASSIGN[dn]; st,_=R.net_step(t,ns); fn=CK+f"mnet_{dn}_s{seed}_n{ns}.npz"
        if os.path.exists(fn): z=np.load(fn); a,b=z["a"],z["b"]
        else: a,b=U.ar(st,xt),U.ar(st,xv); np.savez(fn,a=a,b=b)
        mt=dict(mt,net=a); mv=dict(mv,net=b); e=np.load(C10+f"ro{t}s{ns}_{g}.npy"); me["net"]=e[mk] if mk is not None else e
    x64=x.astype(np.float64); y64=y.astype(np.float64); Cc=L.comps_from_ctx(x64); r=[]
    w4=l1fit(mt,yt,names); Tc=comb(me,w4,names,x64); COMB=mixproj(Tc,Cc)
    extra={}
    if ns==0:
        maes={k:float(np.abs(mv[k][:,:768]-yv).mean()) for k in names}; kb=min(maes,key=maes.get); log(f"  best single on sel: {kb} {np.round(list(maes.values()),3)}")
        extra["BEST1_OURS"]=mixproj(me[kb][:,:768].astype(np.float64),Cc)
        k3=["ridge","seas","net"]; w3=l1fit(mt,yt,k3); extra["NOPANDA_OURS"]=mixproj(comb(me,w3,k3,x64),Cc)
    for b,key in BASES:
        Pb=me[key].astype(np.float64); R.add(r,dn,b,"BASE",0,Pb,y64,x64,grp); R.add(r,dn,b,"COMB",0.4,COMB,y64,x64,grp)
        for k,v in extra.items(): R.add(r,dn,b,k,0.4,v,y64,x64,grp)
    d=pd.DataFrame(r).assign(seed=seed,ns=ns); d.to_csv(f,index=False); log(f"[{dn} s{seed} n{ns}] done {time.time()-t0:.0f}s"); return d
if __name__=="__main__":
    jobs=[(d,s) for d in ("ETTh1","ETTh2","weather") for s in (0,1)]+[(d,1) for d in ("electricity","traffic","solar")]
    for ns in (0,1,2):
        for dn,s in jobs: run(dn,s,ns)
    log("DONE23")
