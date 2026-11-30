import os, sys, time, copy, numpy as np, pandas as pd, torch
os.environ.setdefault("SUITE_OUT","/home/claude/ls19/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls18_run as U, ls8b_lib as L, ls10_run as R, ls11_run as R11
from scipy.optimize import nnls
from utils_ECM import create_error_corrector
OUT="/home/claude/ls19/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True); C18="/home/claude/ls18/out/ck/"; log=U.log
BASES=(("B1_panda","panda"),("B2_seasonal","seas"),("B3_ridge","ridge"),("B4_s0","net"))
def train_xy(X,Y):
    X=torch.tensor(X,dtype=torch.float32); Y=torch.tensor(Y,dtype=torch.float32); Y=(Y-Y.mean((0,1),keepdim=True))/(Y.std((0,1),keepdim=True)+1e-6)
    ds=torch.utils.data.TensorDataset(X,Y); ntr=int(0.7*len(ds)); g=torch.Generator().manual_seed(0); a,b=torch.utils.data.random_split(ds,[ntr,len(ds)-ntr],generator=g)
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
def chunks_apply(ecm,tr0,P,coef):   # tr0 (N,512+768) uncorrected projected trajectory; correct tail chunks 3..5 post-hoc (non-recursive)
    out=P.copy()
    for j in (3,4,5):
        ctx=tr0[:,512+128*j-128:512+128*j]; p=P[:,128*j:128*(j+1)]
        with torch.no_grad(): pe=ecm(torch.tensor(np.stack([ctx,p],-1),dtype=torch.float32))[...,0].numpy()
        out[:,128*j:128*(j+1)]=p+coef*pe
    return out
def proj_mix(x,T):  # T (N,384) tail -> 0.6T+0.4 proj
    Cc=L.comps_from_ctx(x.astype(np.float64)); return 0.6*T+0.4*L.arm_projection(T.astype(np.float64),Cc,Cc,"000a").astype(np.float64)
def main():
    rows=[]
    for dn in ("electricity","traffic","solar"):
        f=CK+f"rows_{dn}.csv"
        if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); continue
        t0=time.time(); x,y,grp,Pc,ex=R.load_group(dn); ch=R11.chains(dn,x); steps=U.make_steps(dn)
        xt,yt,_=U.raw_windows(dn,0,0.7,40); xv,yv,_=U.raw_windows(dn,0.7,0.8,8); xt64=xt.astype(np.float64); xv64=xv.astype(np.float64)
        mt={"panda":np.load(C18+f"tr_{dn}_B1_panda.npy"),"ridge":np.load(C18+f"tr_{dn}_B3_ridge.npy"),"net":np.load(C18+f"tr_{dn}_B4_s0.npy"),"seas":R.seas768(xt64)}
        fv=CK+f"valchains_{dn}.npz"
        if os.path.exists(fv): z=np.load(fv); mv={k:z[k] for k in z.files}
        else: mv={"panda":U.ar(steps["panda"],xv),"ridge":U.ar(steps["ridge"],xv),"net":U.ar(steps["net"],xv),"seas":R.seas768(xv64)}; np.savez(fv,**mv)
        me={"panda":Pc,"ridge":ch["B3_ridge"],"net":ch["B4_s0"],"seas":ch["B2_seasonal"]}; names=["panda","ridge","seas","net"]
        # LS19 stacking weights per chunk (NNLS pooled over train windows, normalised)
        W=np.zeros((6,4))
        for j in range(6):
            A=np.stack([mt[k][:,128*j:128*(j+1)].reshape(-1) for k in names],1).astype(np.float64); b=yt[:,128*j:128*(j+1)].reshape(-1).astype(np.float64); w,_=nnls(A,b); W[j]=w/max(w.sum(),1e-9)
        log(f"[{dn}] stack weights (panda,ridge,seas,net) by chunk:\n{np.round(W,2)}")
        def stack(M): return np.concatenate([sum(W[j][i]*M[k][:,128*j:128*(j+1)] for i,k in enumerate(names)) for j in range(6)],1)
        ST=stack(me); STv=stack(mv); print("val stack MAE %.4f vs members:"%np.abs(STv-yv).mean(),{k:round(float(np.abs(mv[k]-yv).mean()),4) for k in names})
        x64=x.astype(np.float64); y64=y.astype(np.float64); r=[]
        for b,key in BASES:
            Pb=me[key].astype(np.float64); head=Pb[:,:384]
            R.add(r,dn,b,"BASE",0,Pb,y64,x64,grp); R.add(r,dn,b,"STACK",0,ST,y64,x64,grp)
            R.add(r,dn,b,"STACK_OURS",0.4,np.concatenate([ST[:,:384],proj_mix(x64,ST[:,384:])],1),y64,x64,grp)
            # LS20: PROJ -> learned corrector on projected tails
            P_t=np.concatenate([mt[key][:,:384],proj_mix(xt64,mt[key][:,384:])],1); tr_t=np.concatenate([xt,P_t],1)
            X=[];Y=[]
            for j in (3,4,5): X.append(np.stack([tr_t[:,512+128*j-128:512+128*j],P_t[:,128*j:128*(j+1)]],-1)); Y.append((yt[:,128*j:128*(j+1)]-P_t[:,128*j:128*(j+1)])[...,None])
            ecm=train_xy(np.concatenate(X),np.concatenate(Y))
            P_v=np.concatenate([mv[key][:,:384],proj_mix(xv64,mv[key][:,384:])],1); tr_v=np.concatenate([xv,P_v],1)
            best=min((float(np.abs(chunks_apply(ecm,tr_v,P_v,c)-yv).mean()),c) for c in U.COEF); coef=best[1]
            P_e=np.concatenate([head,proj_mix(x64,Pb[:,384:])],1); tr_e=np.concatenate([x,P_e],1); O=chunks_apply(ecm,tr_e,P_e,coef)
            R.add(r,dn,b,"PROJ_UEC",coef,O,y64,x64,grp); log(f"  {dn}/{b} coef {coef}")
        pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"[{dn}] done {time.time()-t0:.0f}s")
    pd.DataFrame(rows).to_csv(OUT+"ls19_rows.csv",index=False); log("DONE")
if __name__=="__main__": main()
