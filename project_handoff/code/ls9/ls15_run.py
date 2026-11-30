import os, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls15/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls8b_lib as L, ls10_run as R, ls11_run as R11, suite as S
C10="/home/claude/ls10/out/ck/"; OUT="/home/claude/ls15/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True); ASSIGN=R.ASSIGN
def log(*a): print(*a,flush=True)
def padded(x): return np.concatenate([np.repeat(x[:,:1],128,1),x[:,:384]],1)
def backtests(g,x):
    f=CK+f"bt_{g}.npz"
    if os.path.exists(f): z=np.load(f); return {k:z[k] for k in z.files}
    xb=padded(x.astype(np.float64)); t=ASSIGN[g]; out={}
    _,r0=R.net_step(t,0); st,_=R.net_step(t,0)
    out["ridge"]=(xb[:,-1:]+r0(S.feats(xb.astype(np.float32))).astype(np.float64))[:,:128]
    out["net"]=np.asarray(st(xb.astype(np.float32)),np.float64)[:,:128]; out["seas"]=R.seas768(xb)[:,:128].astype(np.float64)
    out["panda"]=S.panda_batch(xb.astype(np.float32))[:,:128].astype(np.float64); np.savez(f,**out); return out
def one(rows,g,base,Pb,x,y,grp,mem,bt,sel=None):
    f=CK+f"rows_{g}_{base}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); return
    t0=time.time(); r=[]; x=x.astype(np.float64); y=y.astype(np.float64); Pb=Pb.astype(np.float64); head=Pb[:,:384]; Cc=L.comps_from_ctx(x)
    truth=x[:,384:512]; key={"B1_panda":"panda","B2_seasonal":"seas","B3_ridge":"ridge","B4_s0":"net"}[base]
    names=["base","ridge","seas","net"]; F=[Pb[:,384:]]+[m[:,384:].astype(np.float64) for m in mem]; BT=[bt[key]]+[bt[k] for k in ("ridge","seas","net")]
    if sel is not None: F=[v[sel] for v in F]; BT=[v[sel] for v in BT]; 
    eps=1e-6*np.maximum(x.std(1),1e-3)+1e-12; m=np.nan_to_num(np.stack([np.abs(b-truth).mean(1) for b in BT]),nan=1e6); w=(1/(m+eps))**2; w=w/w.sum(0)
    T=sum(w[k][:,None]*F[k] for k in range(4)); E=sum(0.25*F[k] for k in range(4)); a=0.4
    def proj(Z): return L.arm_projection(Z,Cc,Cc,"000a").astype(np.float64)
    R.add(r,g,base,"BASE",0,Pb,y,x,grp); R.add(r,g,base,"SEL",0,np.concatenate([head,T],1),y,x,grp); R.add(r,g,base,"SELPROJ",a,np.concatenate([head,(1-a)*T+a*proj(T)],1),y,x,grp)
    R.add(r,g,base,"EQ",0,np.concatenate([head,E],1),y,x,grp); R.add(r,g,base,"EQPROJ",a,np.concatenate([head,(1-a)*E+a*proj(E)],1),y,x,grp)
    for k,nm in enumerate(names): R.add(r,g,base,f"MEM_{nm}",0,np.concatenate([head,F[k]],1),y,x,grp)
    # F5: per-window Spearman backtest-rank vs long-horizon-rank
    L1=np.stack([np.abs(F[k]-y[:,384:]).mean(1) for k in range(4)]); rk=lambda v:np.argsort(np.argsort(v,0),0).astype(float)
    a1,a2=rk(m),rk(L1); sp=np.array([np.corrcoef(a1[:,i],a2[:,i])[0,1] if a1[:,i].std()>0 and a2[:,i].std()>0 else np.nan for i in range(a1.shape[1])])
    for s in sorted(set(grp)): mm=grp==s; r.append(dict(group=g,base=base,op="F5",a=0,series=s,spearman=float(np.nanmean(sp[mm])) if np.isfinite(sp[mm]).any() else np.nan,w_base=float(w[0][mm].mean())))
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  {g}/{base} {time.time()-t0:.0f}s")
if __name__=="__main__":
    rows=[]
    for g in ("ETT","weather","electricity","traffic","solar"):
        x,y,grp,Pc,ex=R.load_group(g); ch=R11.chains(g,x); log(f"[{g}] backtests"); bt=backtests(g,x); t=ASSIGN[g]
        mem=[np.load(C10+f"ridge_{g}.npy"),np.load(C10+f"seas_{g}.npy"),np.load(C10+f"ro{t}s0_{g}.npy")]
        for b,P in (("B1_panda",Pc),("B2_seasonal",ch["B2_seasonal"]),("B3_ridge",ch["B3_ridge"]),("B4_s0",ch["B4_s0"])): one(rows,g,b,P,x,y,grp,mem,bt)
    pd.DataFrame(rows).to_csv(OUT+"ls15_rows.csv",index=False); log("DONE")
