import os, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls11/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls8b_lib as L, ls10_run as R
C10="/home/claude/ls10/out/ck/"; OUT="/home/claude/ls11/out/"; CK=OUT+"ck/"
AG=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]; K=8; ASSIGN=R.ASSIGN; GROUPS=("chaotic","ETT","weather","electricity","traffic","solar")
def log(*a): print(*a,flush=True)
def chains(g,x):
    out={}
    if g=="chaotic": return {"B4_s0":R.load_group(g)[4]["B4"]}
    t=ASSIGN[g]; out["B2_seasonal"]=np.load(C10+f"seas_{g}.npy"); out["B3_ridge"]=np.load(C10+f"ridge_{g}.npy"); out["B4_s0"]=np.load(C10+f"ro{t}s0_{g}.npy"); return out
def surrogate(Cc,N,seed):
    tq,amp=L.build(dict(L=Cc,S=Cc,M=Cc,P=(Cc,"se")),"0","0","0","a"); rng=np.random.default_rng(seed); return L.project3(rng.standard_normal((N,tq.shape[1])),tq,amp).astype(np.float64)
def crps_tail(M,y,Rt):   # M (K,N,384)
    t=np.abs(M-y[None]).mean((0,2)); d=np.mean([np.abs(M[j]-M[k]).mean(1) for j in range(len(M)) for k in range(len(M)) if j!=k],0); return t-0.5*d
def one(rows,g,base,Pb,x,y,grp,seed):
    f=CK+f"rows_{g}_{base}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); return
    t0=time.time(); r=[]; x=x.astype(np.float64); y=y.astype(np.float64); Pb=Pb.astype(np.float64); Rt=Pb[:,384:]; N=len(x); head=Pb[:,:384]
    Cc=L.comps_from_ctx(x); P=L.arm_projection(Rt,Cc,Cc,"000a").astype(np.float64); S=surrogate(Cc,N,seed); ramp=np.arange(1,385)[None]/384.0
    R.add(r,g,base,"BASE",0,Pb,y,x,grp)
    for a in AG:
        for op,T,w in (("SEQ",P,a),("PAR1",S,a),("PAR2",S,a*ramp),("SEQR",P,a*ramp)):
            R.add(r,g,base,op,a,np.concatenate([head,(1-w)*Rt+w*T],1),y,x,grp)
    # ensemble at a=0.4
    Ms=np.stack([(1-0.4)*Rt+0.4*surrogate(Cc,N,seed+1+k) for k in range(K)]); med=np.median(Ms,0); ct=crps_tail(Ms,y[:,384:],Rt)
    base_mae=np.abs(Rt-y[:,384:]).mean(1); med_mae=np.abs(med-y[:,384:]).mean(1)
    R.add(r,g,base,"ENS_single",0.4,np.concatenate([head,Ms[0]],1),y,x,grp)
    for s in sorted(set(grp)):
        m=grp==s; r.append(dict(group=g,base=base,op="ENS_set",a=0.4,series=s,crps=float(ct[m].mean()),base_tail_mae=float(base_mae[m].mean()),med_tail_mae=float(med_mae[m].mean())))
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  {g}/{base} {time.time()-t0:.0f}s")
if __name__=="__main__":
    rows=[]
    for g in GROUPS:
        x,y,grp,Pc,ex=R.load_group(g); seed=abs(hash(g))%1000; seed=sum(map(ord,g))
        ch={"B1_panda":Pc}; ch.update(chains(g,x)); log(f"[{g}]")
        for b,P in ch.items(): one(rows,g,b,P,x,y,grp,seed)
        if g!="chaotic":
            f=f"/home/claude/ls10/out/ck/chronos/chronos_{g}.npy"
            if os.path.exists(f): sel=np.load(f"/home/claude/ls10/out/ck/chronos/sel_{g}.npy"); one(rows,g,"B5_chronos",np.load(f),x[sel],y[sel],grp[sel],seed)
    pd.DataFrame(rows).to_csv(OUT+"ls11_rows.csv",index=False); log("DONE")
