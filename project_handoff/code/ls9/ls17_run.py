import os, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls17/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls8b_lib as L, ls10_run as R, ls11_run as R11
C10="/home/claude/ls10/out/ck/"; BT="/home/claude/ls15/out/ck/"; OUT="/home/claude/ls17/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True); ASSIGN=R.ASSIGN
BASES=(("B1_panda","panda"),("B2_seasonal","seas"),("B3_ridge","ridge"),("B4_s0","net")); AM=[0.4,0.6]; AF=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def log(*a): print(*a,flush=True)
def stage1(g,b,Pb,x,mem,bt,key):
    f=CK+f"s1_{g}_{b}.npz"
    if os.path.exists(f): z=np.load(f); return z["T"],z["P"],z["rho"]
    x=x.astype(np.float64); Pb=Pb.astype(np.float64); Cc=L.comps_from_ctx(x); truth=x[:,384:512]
    F=[Pb[:,384:]]+[m[:,384:].astype(np.float64) for m in mem]; B=[bt[key]]+[bt[k] for k in ("ridge","seas","net")]
    eps=1e-6*np.maximum(x.std(1),1e-3)+1e-12; m=np.nan_to_num(np.stack([np.abs(v-truth).mean(1) for v in B]),nan=1e6); w=(1/(m+eps))**2; w=w/w.sum(0)
    T=sum(w[k][:,None]*F[k] for k in range(4)); P=L.arm_projection(T,Cc,Cc,"000a").astype(np.float64); rho=(m[0]+eps)/(m.min(0)+eps)
    np.savez(f,T=T,P=P,rho=rho); return T,P,rho
if __name__=="__main__":
    data={}
    for g in ("ETT","weather","electricity","traffic","solar"):
        x,y,grp,Pc,ex=R.load_group(g); ch=R11.chains(g,x); z=np.load(BT+f"bt_{g}.npz"); bt={k:z[k] for k in z.files}; t=ASSIGN[g]
        mem=[np.load(C10+f"ridge_{g}.npy"),np.load(C10+f"seas_{g}.npy"),np.load(C10+f"ro{t}s0_{g}.npy")]
        for (b,key),P0 in zip(BASES,(Pc,ch["B2_seasonal"],ch["B3_ridge"],ch["B4_s0"])): data[(g,b)]=(P0,x,y,grp)+stage1(g,b,P0,x,mem,bt,key); log(f"  s1 {g}/{b}")
    dev=np.concatenate([data[k][6]-0 for k in data if k[0] in("ETT","weather")]) ; dv=dev-1
    KAP=[max(0.01,float(np.quantile(dv,q))) for q in (0.5,0.75,0.9)]; log("kappas",KAP,"dev rho quantiles",np.quantile(dev,[.1,.5,.9]))
    open(OUT+"kappas.txt","w").write(repr(KAP)); rows=[]
    for (g,b),(P0,x,y,grp,T,P,rho) in data.items():
        f=CK+f"rows_{g}_{b}.csv"
        if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); continue
        r=[]; x=x.astype(np.float64); y=y.astype(np.float64); P0=P0.astype(np.float64); head=P0[:,:384]
        R.add(r,g,b,"BASE",0,P0,y,x,grp); R.add(r,g,b,"SEL",0,np.concatenate([head,T],1),y,x,grp)
        for a in AF: R.add(r,g,b,"FIX",a,np.concatenate([head,(1-a)*T+a*P],1),y,x,grp)
        for am in AM:
            for ki,kap in enumerate(KAP):
                a=(am*np.minimum(1,(rho-1)/kap))[:,None]; R.add(r,g,b,f"ROUTE_{am}_{ki}",0,np.concatenate([head,(1-a)*T+a*P],1),y,x,grp)
        mt=np.abs(T-y[:,384:]).mean(1); mp=np.abs(0.6*T+0.4*P-y[:,384:]).mean(1); lr=np.log((mp+1e-9)/(mt+1e-9))
        for s in sorted(set(grp)): mm=grp==s; r.append(dict(group=g,base=b,op="G3",a=0,series=s,e=float(rho[mm].mean()),lr=float(lr[mm].mean())))
        pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  rows {g}/{b}")
    pd.DataFrame(rows).to_csv(OUT+"ls17_rows.csv",index=False); log("DONE")
