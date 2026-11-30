import os, sys, time, copy, numpy as np, pandas as pd, torch
os.environ.setdefault("SUITE_OUT","/home/claude/ls22/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls18_run as U, ls8b_lib as L, ls10_run as R, ls11_run as R11, suite as S
from scipy.optimize import nnls
from utils_ECM import create_error_corrector
OUT="/home/claude/ls22/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True); log=U.log
R.ASSIGN.update(ETTh1="E",ETTh2="E"); UP="/mnt/user-data/uploads/ts_data/"
BASES=(("B1_panda","panda"),("B2_seasonal","seas"),("B3_ridge","ridge"),("B4_s0","net")); names=["panda","ridge","seas","net"]
def series_slices(dn):   # -> list of (name, 1-D array fit slice, select slice)
    if dn.startswith("ETT") or dn=="weather":
        X=pd.read_csv(UP+dn+".csv").iloc[:,1:].values.astype(np.float32); n=len(X)
        f,v=((8640,10080),(10080,11520)) if dn.startswith("ETT") else ((int(.6*n),int(.7*n)),(int(.7*n),int(.8*n)))
        return [(f"{dn}:{c}",X[f[0]:f[1],c],X[v[0]:v[1],c]) for c in range(X.shape[1])]
    X=np.loadtxt(U.DD+U.FILES[dn],delimiter=","); n=len(X); te=X[int(.8*n):]; cols=[c for c in range(te.shape[1]) if te[:,c].std()>1e-6]
    if len(cols)>20: cols=[cols[i] for i in np.unique(np.linspace(0,len(cols)-1,20).astype(int))]
    return [(f"{dn}:{c}",X[:int(.7*n),c],X[int(.7*n):int(.8*n),c]) for c in cols]
def windows(dn,seed,which):
    f=CK+f"w_{dn}_s{seed}_{which}.npz"
    if os.path.exists(f): z=np.load(f); return z["x"],z["y"]
    rng=np.random.default_rng(1000*seed+(1 if which=="fit" else 2)); nper=(24 if (dn.startswith("ETT") or dn=="weather") else 40) if which=="fit" else 8; W=[]
    for nm,a,b in series_slices(dn):
        r=a if which=="fit" else b
        if len(r)<1280 or r.std()<1e-6: continue
        for s in rng.integers(0,len(r)-1280+1,nper): W.append(r[s:s+1280])
    x,y=S.norm_windows(np.stack(W)); y=y[:,:768]; np.savez(f,x=x,y=y); return x,y
def members(dn,seed,which,x,steps):
    f=CK+f"m_{dn}_s{seed}_{which}.npz"
    if os.path.exists(f): z=np.load(f); return {k:z[k] for k in z.files}
    m={"panda":U.ar(steps["panda"],x),"ridge":U.ar(steps["ridge"],x),"net":U.ar(steps["net"],x),"seas":R.seas768(x.astype(np.float64))}; np.savez(f,**m); return m
def train_ecm(x,y,chain,seed):
    tr=np.concatenate([x,chain],1); X=[];Y=[]
    for j in range(6):
        ctx=tr[:,512+128*j-128:512+128*j]; p=chain[:,128*j:128*(j+1)]; X.append(np.stack([ctx,p],-1)); Y.append((y[:,128*j:128*(j+1)]-p)[...,None])
    X=torch.tensor(np.concatenate(X),dtype=torch.float32); Y=torch.tensor(np.concatenate(Y),dtype=torch.float32); Y=(Y-Y.mean((0,1),keepdim=True))/(Y.std((0,1),keepdim=True)+1e-6)
    torch.manual_seed(seed); ds=torch.utils.data.TensorDataset(X,Y); ntr=int(0.7*len(ds)); g=torch.Generator().manual_seed(seed); a,b=torch.utils.data.random_split(ds,[ntr,len(ds)-ntr],generator=g)
    tl=torch.utils.data.DataLoader(a,batch_size=64,shuffle=True,generator=g); vl=torch.utils.data.DataLoader(b,batch_size=64)
    m,opt,lf,sch,_=create_error_corrector(ecm="linear",input_dim=2,T=128,output_dim=1,hidden_dim=4,device="cpu",loss_type="SmoothL1"); best=None; bv=1e9
    for ep in range(100):
        m.train(); tot=0
        for xb,yb in tl: opt.zero_grad(); l=lf(m(xb),yb); l.backward(); opt.step(); tot+=l.item()*len(xb)
        sch.step(tot/len(a)); m.eval(); v=0
        with torch.no_grad():
            for xb,yb in vl: v+=lf(m(xb),yb).item()*len(xb)
        if v<bv: bv=v; best=copy.deepcopy(m)
    best.eval(); return best
def run(dn,seed):
    f=CK+f"rows_{dn}_s{seed}.csv"
    if os.path.exists(f): return pd.read_csv(f)
    t0=time.time(); g="ETT" if dn.startswith("ETT") else dn; x,y,grp,Pc,_=R.load_group(g); ch=R11.chains(g,x)
    if g=="ETT":
        mk=np.array([s.startswith(dn) for s in grp]); x,y,grp,Pc=x[mk],y[mk],grp[mk],Pc[mk]; ch={k:v[mk] for k,v in ch.items()}
    steps=U.make_steps(dn); xt,yt=windows(dn,seed,"fit"); xv,yv=windows(dn,seed,"sel"); log(f"[{dn} s{seed}] eval {x.shape} fit {xt.shape} sel {xv.shape}")
    mt=members(dn,seed,"fit",xt,steps); mv=members(dn,seed,"sel",xv,steps); me={"panda":Pc,"ridge":ch["B3_ridge"],"net":ch["B4_s0"],"seas":ch["B2_seasonal"]}; log(f"  members done {time.time()-t0:.0f}s")
    W0=np.zeros((6,4))
    for j in range(6):
        A=np.stack([mt[k][:,128*j:128*(j+1)].reshape(-1) for k in names],1).astype(np.float64); b=yt[:,128*j:128*(j+1)].reshape(-1).astype(np.float64); w,_=nnls(A,b); W0[j]=w/max(w.sum(),1e-9)
    stack=lambda M: np.concatenate([sum(W0[j][i]*M[k][:,128*j:128*(j+1)] for i,k in enumerate(names)) for j in range(6)],1)
    Ft=torch.tensor(np.stack([mt[k][:,:768] for k in names],-1),dtype=torch.float32); Yt=torch.tensor(yt,dtype=torch.float32)
    lg=torch.tensor(np.log(np.clip(W0,1e-4,1)),dtype=torch.float32,requires_grad=True); opt=torch.optim.Adam([lg],lr=0.05)
    for s in range(300):
        opt.zero_grad(); T=(Ft*torch.softmax(lg,-1).repeat_interleave(128,0)[None]).sum(-1); l=(T-Yt).abs().mean(); l.backward(); opt.step()
    w=torch.softmax(lg,-1).detach(); log(f"  L2 W0 chunk0/5: {np.round(W0[0],2)} {np.round(W0[5],2)}  L1 W: {np.round(w[0].numpy(),2)} {np.round(w[5].numpy(),2)}")
    wf=w.repeat_interleave(128,0).numpy(); Te=(np.stack([me[k][:,:768] for k in names],-1)*wf[None]).sum(-1).astype(np.float64); S2=stack(me).astype(np.float64)
    x64=x.astype(np.float64); y64=y.astype(np.float64); Cc=L.comps_from_ctx(x64); proj=lambda T: L.arm_projection(T,Cc,Cc,"000a").astype(np.float64)
    r=[]
    for b,key in BASES:
        Pb=me[key].astype(np.float64); Rt=Pb[:,384:]; R.add(r,dn,b,"BASE",0,Pb,y64,x64,grp)
        R.add(r,dn,b,"OURS",0.4,np.concatenate([Pb[:,:384],0.6*Rt+0.4*proj(Rt)],1),y64,x64,grp)
        R.add(r,dn,b,"STACK",0,S2,y64,x64,grp); R.add(r,dn,b,"L1STACK",0,Te,y64,x64,grp)
        R.add(r,dn,b,"L1STACK_OURS",0.4,np.concatenate([Te[:,:384],0.6*Te[:,384:]+0.4*proj(Te[:,384:])],1),y64,x64,grp)
        ecm=train_ecm(xt,yt,mt[key],seed); best=(1e9,0)
        for c in U.COEF:
            pv=U.ar(U.seas_step(mv["seas"]),xv,ecm,c) if key=="seas" else U.ar(steps[key],xv,ecm,c); best=min(best,(float(np.abs(pv-yv).mean()),c))
        coef=best[1]; ev=U.ar(U.seas_step(Pb[:,:768].astype(np.float32)),x,ecm,coef) if key=="seas" else U.ar(steps[key],x,ecm,coef)
        R.add(r,dn,b,"UEC",coef,ev.astype(np.float64),y64,x64,grp); log(f"  {dn} s{seed} {b} coef {coef} {time.time()-t0:.0f}s")
    d=pd.DataFrame(r).assign(seed=seed); d.to_csv(f,index=False); return d
if __name__=="__main__":
    seeds=[0,1]
    jobs=[(d,s) for s in seeds for d in ("ETTh1","ETTh2","weather")]+[("electricity",1),("traffic",1),("solar",1)]
    for dn,s in jobs: run(dn,s)
    log("DONE")
