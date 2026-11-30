import os, sys, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls9b/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import suite as S, gap_check as G, lane_ew as LE, ls8b_lib as L
D="/mnt/user-data/uploads/Desktop/UNSW_Panda/panda_longhorizon_gap/results_confirm13/"; OUT="/home/claude/ls9b/out/"; CK=OUT+"ck/"
EV={"ETTh1":"E","ETTh2":"E","ETTm1":"E","ETTm2":"E","weather":"W"}; A=[0.05,0.1,0.15,0.2,0.25,0.3,0.35,0.4,0.45,0.5,0.6,0.7,0.8,0.9,1.0]; NSTOP=600
full=lambda Pb,tail: np.concatenate([Pb[:,:384],np.asarray(tail,np.float32)],1)
def log(*a): print(*a,flush=True)
def seas768(x):
    P=LE.pick_period(x); out=np.zeros((len(x),768),np.float32)
    for p in set(P.tolist()):
        m=P==p; K=max(1,min(3,512//p)); tile=np.mean([x[m][:,512-(j+1)*p:512-j*p] for j in range(K)],0); out[m]=np.stack([tile[:,i%p] for i in range(768)],1)
    return out
def chain_ck(name,x,step):
    f=CK+name+".npy"
    if os.path.exists(f): return np.load(f)
    t0=time.time(); P=G.chain(step,x); np.save(f,P); log(f"  chain {name} {P.shape} {time.time()-t0:.0f}s"); return P
rows=[]; t0=time.time()
for t in "EW":
    arm,r,tag=LE.get_arm(f"S:{t}",0,False,{},True,False); assert tag==f"RO_S_{t}_s0"; step=LE.arm_step(arm,r,False,LE.TID[t])
    z=np.load(D+f"ls/pool_{t}_stop.npz"); ix=np.unique(np.linspace(0,len(z["x"])-1,NSTOP).astype(int))
    sets=[dict(dn="stop_"+t,x=z["x"][ix].astype(np.float64),y=z["y"][ix].astype(np.float64),grp=np.arange(len(ix)),pan=None)]
    for dn,ty in EV.items():
        if ty!=t: continue
        e=np.load(D+f"l1/eval_{dn}.npz",allow_pickle=True); sets.append(dict(dn=dn,x=e["x"].astype(np.float64),y=e["y"].astype(np.float64),grp=e["grp"],pan=np.load(D+f"lane/panda_chain_{dn}.npy")))
    for s in sets:
        s["Pb"]=chain_ck(f"ro_chain_{s['dn']}",s["x"],step).astype(np.float64); Cc=L.comps_from_ctx(s["x"]); R=s["Pb"][:,384:]; P=L.arm_projection(R,Cc,Cc,"000a")
        L.add_rows(rows,s["dn"],t,"BASE",s["Pb"],s["y"],s["grp"])
        for a in A: L.add_rows(rows,s["dn"],t,f"BLEND_{a}",full(s["Pb"],(1-a)*R+a*P),s["y"],s["grp"])
        L.add_rows(rows,s["dn"],t,"PROJ_1.0",full(s["Pb"],P),s["y"],s["grp"])
        if s["pan"] is not None: L.add_rows(rows,s["dn"],t,"PANDA",s["pan"],s["y"],s["grp"]); L.add_rows(rows,s["dn"],t,"SEAS",seas768(s["x"]),s["y"],s["grp"])
        pd.DataFrame(rows).to_csv(OUT+"ls9b_rows.csv",index=False); log(f"{s['dn']} done {time.time()-t0:.0f}s")
log("DONE")
