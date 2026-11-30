import os, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls12/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls8b_lib as L, ls10_run as R, ls11_run as R11
OUT="/home/claude/ls12/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True)
GRID=[(am,d0) for am in (0.4,0.6,0.8) for d0 in (0.3,0.5,0.7)]
def log(*a): print(*a,flush=True)
def one(rows,g,base,Pb,x,y,grp):
    f=CK+f"rows_{g}_{base}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); return
    t0=time.time(); r=[]; x=x.astype(np.float64); y=y.astype(np.float64); Pb=Pb.astype(np.float64); Rt=Pb[:,384:]; head=Pb[:,:384]
    Cc=L.comps_from_ctx(x); P=L.arm_projection(Rt,Cc,Cc,"000a").astype(np.float64)
    rr=Rt.std(1)/np.maximum(x.std(1),1e-8); delta=np.maximum(0,1-rr)[:,None]
    for am,d0 in GRID:
        a=am*np.minimum(1,delta/d0); R.add(r,g,base,f"G_{am}_{d0}",0,np.concatenate([head,(1-a)*Rt+a*P],1),y,x,grp)
        r.extend([dict(group=g,base=base,op=f"GDOSE_{am}_{d0}",a=float(a.mean()),series=s,mean_dose=float(a[grp==s].mean())) for s in sorted(set(grp))])
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  {g}/{base} {time.time()-t0:.0f}s")
if __name__=="__main__":
    rows=[]
    for g in ("chaotic","ETT","weather","electricity","traffic","solar","exchange"):
        try: x,y,grp,Pc,ex=R.load_group(g)
        except Exception as e: log("skip",g,e); continue
        ch={"B1_panda":Pc}
        try: ch.update(R11.chains(g,x))
        except Exception as e: log("chains fail",g,e)
        log(f"[{g}]")
        for b,P in ch.items(): one(rows,g,b,P,x,y,grp)
        if g not in("chaotic",):
            f=f"/home/claude/ls10/out/ck/chronos/chronos_{g}.npy"
            if os.path.exists(f): sel=np.load(f"/home/claude/ls10/out/ck/chronos/sel_{g}.npy"); one(rows,g,"B5_chronos",np.load(f),x[sel],y[sel],grp[sel])
    pd.DataFrame(rows).to_csv(OUT+"ls12_rows.csv",index=False); log("DONE")
