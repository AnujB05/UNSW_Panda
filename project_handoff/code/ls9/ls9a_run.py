import os, sys, json, time, numpy as np, pandas as pd
os.environ.setdefault("SUITE_OUT","/home/claude/ls9/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import suite as S, gap_check as G, lane_chaos as LC, ls8b_lib as L
OUT="/home/claude/ls9/out/"; CK=OUT; full=lambda Pb,tail: np.concatenate([Pb[:,:384],np.asarray(tail,np.float32)],1)
A=[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0]
def log(*a): print(*a,flush=True)
t0=time.time()
# 1. windows (frozen rules)
fw=CK+"ls9a_windows.npz"
if os.path.exists(fw): z=np.load(fw,allow_pickle=True); x,y,grp=z["x"],z["y"],z["grp"]
else:
    sel=json.load(open("c9data/pool/pool_selection.json"))["systems"]; names=[r["name"] for r in sel if r.get("split")=="test"]; assert len(names)==29
    idx=lambda n: np.unique(np.linspace(0,n-1,3).astype(int)); ev=[]
    for nm in names:
        a=np.atleast_2d(S._ch0(f"c9data/pool/sys_{nm}.npz")); ev.append((nm,a[idx(len(a))]))
    E=S.eval_windows(ev,4,np.random.default_rng(7),hor=768); x=np.concatenate([e[1] for e in E]); y=np.concatenate([e[2] for e in E])[:,:768]; grp=np.concatenate([[e[0]]*len(e[1]) for e in E])
    np.savez(fw,x=x,y=y,grp=grp)
log(f"windows {x.shape} systems {len(set(grp))} {time.time()-t0:.0f}s")
# 2. Panda chain
fp=CK+"ls9a_panda_chain.npy"
if os.path.exists(fp): Pc=np.load(fp)
else: Pc=G.chain(S.panda_batch,x); np.save(fp,Pc)
log(f"panda chain {Pc.shape} {time.time()-t0:.0f}s")
# 3. R chain (net given Panda forecasts)
fr=CK+"ls9a_R_chain.npy"
if os.path.exists(fr): Pb=np.load(fr)
else:
    arm,r,tag=LC.get_arm("S:C",0,True,{},False,True,"F"); assert tag=="RP_S_C_s0"
    step=LC.arm_step(arm,r,True,0,"F"); Pb=G.chain(step,x); np.save(fr,Pb)
log(f"R chain {Pb.shape} {time.time()-t0:.0f}s")
# 4. arms
R=Pb[:,384:]; Cc=L.comps_from_ctx(x); P=L.arm_projection(R,Cc,Cc,"000a"); rows=[]
L.add_rows(rows,"test_C","C","BASE",Pb,y,grp); L.add_rows(rows,"test_C","C","PANDA",Pc,y,grp); L.add_rows(rows,"test_C","C","PROJ_1.0",full(Pb,P),y,grp)
for a in A: L.add_rows(rows,"test_C","C",f"BLEND_{a}",full(Pb,(1-a)*R+a*P),y,grp)
pd.DataFrame(rows).to_csv(OUT+"ls9a_rows.csv",index=False); log(f"DONE rows {len(rows)} {time.time()-t0:.0f}s")
