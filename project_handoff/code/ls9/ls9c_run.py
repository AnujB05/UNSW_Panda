import os, sys, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls9c/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import suite as S, gap_check as G, lane_ew as LE, ls8b_lib as L
DD="/home/claude/ls9c/data/"; OUT="/home/claude/ls9c/out/"; CK=OUT+"ck/"
FILES={"electricity":"electricity.txt","traffic":"traffic.txt","solar":"solar_AL.txt","exchange":"exchange_rate.txt"}; ASSIGN={"electricity":"E","traffic":"E","solar":"W","exchange":"E"}; AF={"E":0.2,"W":0.4}; NPER=8; NSER=20
full=lambda Pb,tail: np.concatenate([Pb[:,:384],np.asarray(tail,np.float32)],1)
def log(*a): print(*a,flush=True)
def seas768(x):
    P=LE.pick_period(x); out=np.zeros((len(x),768),np.float32)
    for p in set(P.tolist()):
        m=P==p; K=max(1,min(3,512//p)); tile=np.mean([x[m][:,512-(j+1)*p:512-j*p] for j in range(K)],0); out[m]=np.stack([tile[:,i%p] for i in range(768)],1)
    return out
def ck(name,fn):
    f=CK+name+".npy"
    if os.path.exists(f): return np.load(f)
    t0=time.time(); v=fn(); np.save(f,v); log(f"  {name} {v.shape} {time.time()-t0:.0f}s"); return v
def windows(dn):
    f=CK+f"win_{dn}.npz"
    if os.path.exists(f): z=np.load(f,allow_pickle=True); return z["x"],z["y"],z["grp"]
    X=np.loadtxt(DD+FILES[dn],delimiter=","); te=X[int(0.8*len(X)):]; cols=[c for c in range(te.shape[1]) if te[:,c].std()>1e-6]
    if len(cols)>NSER: cols=[cols[i] for i in np.unique(np.linspace(0,len(cols)-1,NSER).astype(int))]
    E=S.eval_windows([(f"{dn}:{c}",te[:,c][None]) for c in cols],NPER,np.random.default_rng(7),hor=768)
    x=np.concatenate([e[1] for e in E]); y=np.concatenate([e[2] for e in E])[:,:768]; grp=np.concatenate([[e[0]]*len(e[1]) for e in E]); np.savez(f,x=x,y=y,grp=grp); return x,y,grp
nets={}
for t in "EW":
    arm,r,tag=LE.get_arm(f"S:{t}",0,False,{},True,False); nets[t]=LE.arm_step(arm,r,False,LE.TID[t])
rows=[]; t0=time.time()
for dn in FILES:
    x,y,grp=windows(dn); x=x.astype(np.float64); y=y.astype(np.float64); log(f"[{dn}] {x.shape} series {len(set(grp))} {time.time()-t0:.0f}s")
    Pc=ck(f"panda_{dn}",lambda: G.chain(S.panda_batch,x)); L.add_rows(rows,dn,ASSIGN[dn],"PANDA",Pc,y,grp); L.add_rows(rows,dn,ASSIGN[dn],"SEAS",seas768(x),y,grp)
    Cc=L.comps_from_ctx(x)
    for t in "EW":
        Pb=ck(f"ro{t}_{dn}",lambda: G.chain(nets[t],x)).astype(np.float64); R=Pb[:,384:]; P=L.arm_projection(R,Cc,Cc,"000a"); a=AF[t]
        L.add_rows(rows,dn,ASSIGN[dn],f"BASE_{t}",Pb,y,grp); L.add_rows(rows,dn,ASSIGN[dn],f"PIPE_{t}",full(Pb,(1-a)*R+a*P),y,grp)
        for b in (0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0): L.add_rows(rows,dn,ASSIGN[dn],f"FR_{t}_{b}",full(Pb,(1-b)*R+b*P),y,grp)
    pd.DataFrame(rows).to_csv(OUT+"ls9c_rows.csv",index=False); log(f"[{dn}] done {time.time()-t0:.0f}s")
log("DONE")
