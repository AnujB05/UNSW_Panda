import os, sys, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls10/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import suite as S, gap_check as G, lane_ew as LE, ls8b_lib as L
D="/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"; OUT="/home/claude/ls10/out/"; CK=OUT+"ck/"; B9=("/home/claude/ls9b/out/ck/"); C9="/home/claude/ls9c/out/ck/"; A9="/home/claude/ls9/out/"
AG=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]; ASSIGN={"ETT":"E","weather":"W","electricity":"E","traffic":"E","solar":"W","exchange":"E"}
def log(*a): print(*a,flush=True)
def seas768(x):
    P=LE.pick_period(x); out=np.zeros((len(x),768),np.float32)
    for p in set(P.tolist()):
        m=P==p; K=max(1,min(3,512//p)); tile=np.mean([x[m][:,512-(j+1)*p:512-j*p] for j in range(K)],0); out[m]=np.stack([tile[:,i%p] for i in range(768)],1)
    return out
def ckp(name,fn):
    f=CK+name+".npy"
    if os.path.exists(f): return np.load(f)
    t0=time.time(); v=fn(); np.save(f,v); log(f"  {name} {v.shape} {time.time()-t0:.0f}s"); return v
def load_group(g):
    if g=="chaotic": z=np.load(A9+"ls9a_windows.npz",allow_pickle=True); return z["x"],z["y"],z["grp"],np.load(A9+"ls9a_panda_chain.npy"),dict(B4=np.load(A9+"ls9a_R_chain.npy"))
    if g=="ETT":
        xs,ys,gs,ps=[],[],[],[]
        for dn in ("ETTh1","ETTh2","ETTm1","ETTm2"):
            e=np.load(D+f"l1/eval_{dn}.npz",allow_pickle=True); xs.append(e["x"]); ys.append(e["y"]); gs.append(np.array([dn+":"+str(s) for s in e["grp"]])); ps.append(np.load(D+f"lane/panda_chain_{dn}.npy"))
        return np.concatenate(xs),np.concatenate(ys),np.concatenate(gs),np.concatenate(ps),{}
    if g=="weather": e=np.load(D+"l1/eval_weather.npz",allow_pickle=True); return e["x"],e["y"],e["grp"],np.load(D+"lane/panda_chain_weather.npy"),{}
    w=np.load(C9+f"win_{g}.npz",allow_pickle=True); return w["x"],w["y"],w["grp"],np.load(C9+f"panda_{g}.npy"),{}
nets={}
def net_step(t,sd):
    if (t,sd) not in nets: arm,r,tag=LE.get_arm(f"S:{t}",sd,False,{},True,False); assert tag==f"RO_S_{t}_s{sd}"; nets[(t,sd)]=(LE.arm_step(arm,r,False,LE.TID[t]),r)
    return nets[(t,sd)]
# ---- operators
rk=lambda v: np.argsort(np.argsort(v,axis=1),axis=1)
def ops(R,x,seed=0):
    Cc=L.comps_from_ctx(x); tq,amp=L.build(dict(L=Cc,S=Cc,M=Cc,P=(Cc,"se")),"0","0","0","a"); amp=amp.copy(); amp[:,0]=np.abs(tq.sum(1)); n=R.shape[1]
    out={"OURS":L.arm_projection(R,Cc,Cc,"000a").astype(np.float64)}
    sd=R.std(1,keepdims=True)+1e-9; out["C1"]=R.mean(1,keepdims=True)+(R-R.mean(1,keepdims=True))*np.clip(Cc["sig"][:,None]/sd,0,10)
    out["C2"]=np.take_along_axis(tq,rk(R),1)
    out["C3"]=np.fft.irfft(amp*np.exp(1j*np.angle(np.fft.rfft(R,axis=1))),n=n,axis=1)
    rng=np.random.default_rng(seed); out["C4"]=R+rng.standard_normal(R.shape)*np.sqrt(np.maximum(0,Cc["sig"][:,None]**2-sd**2))
    return out
def ds_metrics(A,Y,X):
    p,y=A[:,384:],Y[:,384:]; hi=np.quantile(X,0.9,axis=1)[:,None]; lo=np.quantile(X,0.1,axis=1)[:,None]
    peak=0.5*(np.abs(p.max(1)-y.max(1))+np.abs(p.min(1)-y.min(1)))
    exc=0.5*(np.abs((p>hi).mean(1)-(y>hi).mean(1))+np.abs((p<lo).mean(1)-(y<lo).mean(1)))
    q=lambda a: np.quantile(np.abs(a[:,6:]-a[:,:-6]),0.95,axis=1); ramp=np.abs(q(p)-q(y))
    k=int(0.1*p.shape[1]); top=lambda a: np.argsort(-a,1)[:,:k]; f1=np.zeros(len(p))
    for i in range(len(p)): f1[i]=len(set(top(p)[i])&set(top(y)[i]))/k
    return dict(ds_peak=peak,ds_exc=exc,ds_ramp=ramp,ds_f1=f1)
def add(rows,g,base,op,a,A,Y,X,grp):
    M=L.metrics(A,Y); M.update(ds_metrics(A,Y,X))
    for s in sorted(set(grp)):
        m=grp==s; rows.append(dict(group=g,base=base,op=op,a=a,series=s,**{k:float(np.clip(v[m],0,10).mean() if k=="spread" else v[m].mean()) for k,v in M.items()}))
def run_base(rows,g,base,Pb,x,y,grp):
    f=CK+f"rows_{g}_{base}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); return
    t0=time.time(); r=[]; x=x.astype(np.float64); y=y.astype(np.float64); Pb=Pb.astype(np.float64); R=Pb[:,384:]
    add(r,g,base,"BASE",0,Pb,y,x,grp); O=ops(R,x)
    for op,P in O.items():
        for a in AG: add(r,g,base,op,a,np.concatenate([Pb[:,:384],(1-a)*R+a*P],1),y,x,grp)
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  rows {g}/{base} {time.time()-t0:.0f}s")
if __name__=="__main__":
    rows=[]; t0=time.time()
    for g in ("chaotic","ETT","weather","electricity","traffic","solar","exchange"):
        x,y,grp,Pc,ex=load_group(g); log(f"[{g}] {x.shape} {len(set(grp))} series {time.time()-t0:.0f}s"); xx=x.astype(np.float64)
        run_base(rows,g,"B1_panda",Pc,x,y,grp)
        if g=="chaotic": run_base(rows,g,"B4_s0",ex["B4"],x,y,grp); continue
        t=ASSIGN[g]; run_base(rows,g,"B2_seasonal",ckp(f"seas_{g}",lambda: seas768(xx)),x,y,grp)
        _,r0=net_step(t,0); ridge=lambda h: h[:,-1:]+r0(S.feats(h)).astype(np.float32)
        run_base(rows,g,"B3_ridge",ckp(f"ridge_{g}",lambda: G.chain(ridge,xx)),x,y,grp)
        for sd in (0,1,2):
            st,_=net_step(t,sd); run_base(rows,g,f"B4_s{sd}",ckp(f"ro{t}s{sd}_{g}",lambda: G.chain(st,xx)),x,y,grp)
    pd.DataFrame(rows).to_csv(OUT+"ls10_rows.csv",index=False); log("DONE")
