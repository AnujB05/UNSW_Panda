import os, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls16/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls8b_lib as L, ls10_run as R, ls11_run as R11
C10="/home/claude/ls10/out/ck/"; BT="/home/claude/ls15/out/ck/"; OUT="/home/claude/ls16/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True); ASSIGN=R.ASSIGN
AM=[0.4,0.6]; TAU=[0.05,0.1,0.2,0.4]; AF=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def log(*a): print(*a,flush=True)
def one(rows,g,base,Pb,x,y,grp,mem,bt):
    f=CK+f"rows_{g}_{base}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); return
    t0=time.time(); r=[]; x=x.astype(np.float64); y=y.astype(np.float64); Pb=Pb.astype(np.float64); head=Pb[:,:384]; Cc=L.comps_from_ctx(x); truth=x[:,384:512]
    key={"B1_panda":"panda","B2_seasonal":"seas","B3_ridge":"ridge","B4_s0":"net"}[base]
    F=[Pb[:,384:]]+[m[:,384:].astype(np.float64) for m in mem]; B=[bt[key]]+[bt[k] for k in ("ridge","seas","net")]
    eps=1e-6*np.maximum(x.std(1),1e-3)+1e-12; m=np.nan_to_num(np.stack([np.abs(b-truth).mean(1) for b in B]),nan=1e6); w=(1/(m+eps))**2; w=w/w.sum(0)
    T=sum(w[k][:,None]*F[k] for k in range(4)); P=L.arm_projection(T,Cc,Cc,"000a").astype(np.float64)
    e=(m.min(0)/np.maximum(x.std(1),1e-3))[:,None]
    R.add(r,g,base,"BASE",0,Pb,y,x,grp); R.add(r,g,base,"SEL",0,np.concatenate([head,T],1),y,x,grp)
    for a in AF: R.add(r,g,base,"FIX",a,np.concatenate([head,(1-a)*T+a*P],1),y,x,grp)
    for am in AM:
        for tau in TAU:
            a=am*np.minimum(1,e/tau); R.add(r,g,base,f"ROUTE_{am}_{tau}",0,np.concatenate([head,(1-a)*T+a*P],1),y,x,grp)
    # G3 diagnostic: per-window e vs log MAE ratio of projection(a=0.4) vs T
    mt=np.abs(T-y[:,384:]).mean(1); mp=np.abs(0.6*T+0.4*P-y[:,384:]).mean(1); lr=np.log((mp+1e-9)/(mt+1e-9))
    for s in sorted(set(grp)): mm=grp==s; r.append(dict(group=g,base=base,op="G3",a=0,series=s,e=float(e[mm].mean()),lr=float(lr[mm].mean())))
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  {g}/{base} {time.time()-t0:.0f}s")
if __name__=="__main__":
    rows=[]
    for g in ("ETT","weather","electricity","traffic","solar"):
        x,y,grp,Pc,ex=R.load_group(g); ch=R11.chains(g,x); z=np.load(BT+f"bt_{g}.npz"); bt={k:z[k] for k in z.files}; t=ASSIGN[g]; log(f"[{g}]")
        mem=[np.load(C10+f"ridge_{g}.npy"),np.load(C10+f"seas_{g}.npy"),np.load(C10+f"ro{t}s0_{g}.npy")]
        for b,P in (("B1_panda",Pc),("B2_seasonal",ch["B2_seasonal"]),("B3_ridge",ch["B3_ridge"]),("B4_s0",ch["B4_s0"])): one(rows,g,b,P,x,y,grp,mem,bt)
    pd.DataFrame(rows).to_csv(OUT+"ls16_rows.csv",index=False); log("DONE")
