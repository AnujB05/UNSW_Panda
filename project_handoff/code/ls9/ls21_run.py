import os, sys, time, numpy as np, pandas as pd, torch
os.environ.setdefault("SUITE_OUT","/home/claude/ls21/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
import ls18_run as U, ls8b_lib as L, ls10_run as R, ls11_run as R11, ls19_run as W19
from scipy.optimize import nnls
OUT="/home/claude/ls21/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True); C18="/home/claude/ls18/out/ck/"; C19="/home/claude/ls19/out/ck/"; log=U.log
torch.manual_seed(0); torch.set_num_threads(2); LAMS=[0,0.02,0.05,0.1,0.2,0.5]; names=["panda","ridge","seas","net"]
def welch_t(z):   # (N,432) -> (N,bins) mean power
    seg=z.unfold(1,128,64); w=torch.hann_window(128); sp=torch.fft.rfft(seg*w,dim=-1).abs()**2; return sp.mean(1)[:,1:]
def real_loss(Y,T):   # tail steps 337-768 vs truth
    a,b=Y[:,336:],T[:,336:]; pa,pb=welch_t(a),welch_t(b); psd=torch.log10((pa+1e-6)/(pb+1e-6)).abs().clamp(max=4).mean()
    marg=(torch.sort(a,1).values-torch.sort(b,1).values).abs().mean(); return psd+marg
def fit(F,P0,y,lam,W0,a0=0.3,steps=300):
    # F (N,768,4) tensor; P0 (N,384) tail projection; y (N,768)
    lg=torch.tensor(np.log(np.repeat(np.clip(W0,1e-4,1)[:,None,:],128,1).reshape(6,128,4)[:,0,:]),dtype=torch.float32,requires_grad=True); la=torch.tensor(np.log(a0/(1-a0)),dtype=torch.float32,requires_grad=True); opt=torch.optim.Adam([lg,la],lr=0.05)
    for s in range(steps):
        opt.zero_grad(); Y=apply(F,P0,lg,la); loss=(Y-y).abs().mean()+lam*real_loss(Y,y); loss.backward(); opt.step()
    return lg.detach(),la.detach()
def apply(F,P0,lg,la):
    w=torch.softmax(lg,-1).repeat_interleave(128,0)   # (768,4)
    T=(F*w[None]).sum(-1); a=torch.sigmoid(la); return torch.cat([T[:,:384],(1-a)*T[:,384:]+a*P0],1)
def main():
    rows=[]; info=[]
    for dn in ("electricity","traffic","solar"):
        f=CK+f"rows_{dn}.csv"
        if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); continue
        t0=time.time(); x,y,grp,Pc,ex=R.load_group(dn); ch=R11.chains(dn,x); xt,yt,_=U.raw_windows(dn,0,0.7,40); xv,yv,_=U.raw_windows(dn,0.7,0.8,8)
        mt={"panda":np.load(C18+f"tr_{dn}_B1_panda.npy"),"ridge":np.load(C18+f"tr_{dn}_B3_ridge.npy"),"net":np.load(C18+f"tr_{dn}_B4_s0.npy"),"seas":R.seas768(xt.astype(np.float64))}
        z=np.load(C19+f"valchains_{dn}.npz"); mv={k:z[k] for k in z.files}; me={"panda":Pc,"ridge":ch["B3_ridge"],"net":ch["B4_s0"],"seas":ch["B2_seasonal"]}
        W0=np.zeros((6,4))
        for j in range(6):
            A=np.stack([mt[k][:,128*j:128*(j+1)].reshape(-1) for k in names],1).astype(np.float64); b=yt[:,128*j:128*(j+1)].reshape(-1).astype(np.float64); w,_=nnls(A,b); W0[j]=w/max(w.sum(),1e-9)
        def stk(M): return np.concatenate([sum(W0[j][i]*M[k][:,128*j:128*(j+1)] for i,k in enumerate(names)) for j in range(6)],1)
        def prep(M,xx,yy):
            T0=stk(M); Cc=L.comps_from_ctx(xx.astype(np.float64)); P0=L.arm_projection(T0[:,384:].astype(np.float64),Cc,Cc,"000a")
            return torch.tensor(np.stack([M[k][:,:768] for k in names],-1),dtype=torch.float32),torch.tensor(P0,dtype=torch.float32),(torch.tensor(yy,dtype=torch.float32) if yy is not None else None),T0
        Ft,Pt,Yt,_=prep(mt,xt,yt); Fv,Pv,Yv,_=prep(mv,xv,yv); Fe,Pe,_,T0e=prep(me,x,None)
        res={}
        for lam in LAMS:
            lg,la=fit(Ft,Pt,Yt,lam,W0); 
            with torch.no_grad(): mt_=float((apply(Ft,Pt,lg,la)-Yt).abs().mean()); mv_=float((apply(Fv,Pv,lg,la)-Yv).abs().mean())
            res[lam]=(lg,la,mt_,mv_); log(f"  {dn} lam {lam}: train MAE {mt_:.4f} val MAE {mv_:.4f} a={float(torch.sigmoid(la)):.2f}")
        base=res[0][3]; ok=[l for l in LAMS if res[l][3]<=1.02*base]; lam=max(ok); lg,la,mt_,mv_=res[lam]
        with torch.no_grad(): Ye=apply(Fe,Pe,lg,la).numpy().astype(np.float64)
        info.append(dict(dataset=dn,lam=lam,a=float(torch.sigmoid(la)),train_mae=mt_,val_mae=mv_,gap=mv_/mt_)); log(f"[{dn}] chosen lambda {lam} a {float(torch.sigmoid(la)):.2f} val/train {mv_/mt_:.2f}")
        x64=x.astype(np.float64); y64=y.astype(np.float64); r=[]
        for b,key in W19.BASES:
            R.add(r,dn,b,"BASE",0,me[key].astype(np.float64),y64,x64,grp); R.add(r,dn,b,"JOINT",lam,Ye,y64,x64,grp)
        pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); pd.DataFrame(info).to_csv(CK+f"info_{dn}.csv",index=False); log(f"[{dn}] done {time.time()-t0:.0f}s")
    pd.DataFrame(rows).to_csv(OUT+"ls21_rows.csv",index=False); log("DONE")
if __name__=="__main__": main()
