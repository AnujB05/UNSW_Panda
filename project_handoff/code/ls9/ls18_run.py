import os, sys, time, copy, numpy as np, pandas as pd, torch
os.environ.setdefault("SUITE_OUT","/home/claude/ls18/out"); os.environ.setdefault("SUITE_CPU","1"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
sys.path.insert(0,"/home/claude/ls18/repos/UEC-STD/exp")
import ls8b_lib as L, ls10_run as R, ls11_run as R11, suite as S
from utils_ECM import create_error_corrector
torch.set_num_threads(2); torch.manual_seed(0); np.random.seed(0)
DD="/home/claude/ls9c/data/"; OUT="/home/claude/ls18/out/"; CK=OUT+"ck/"; os.makedirs(CK,exist_ok=True); C10="/home/claude/ls10/out/ck/"
FILES={"electricity":"electricity.txt","traffic":"traffic.txt","solar":"solar_AL.txt","exchange":"exchange_rate.txt"}; ASSIGN=R.ASSIGN
COEF=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]; AF=[0.1,0.2,0.3,0.4,0.5,0.6,0.8,1.0]
def log(*a): print(*a,flush=True)
def raw_windows(dn,lo,hi,nper):
    f=CK+f"w_{dn}_{lo}_{hi}.npz"
    if os.path.exists(f): z=np.load(f,allow_pickle=True); return z["x"],z["y"],z["grp"]
    X=np.loadtxt(DD+FILES[dn],delimiter=","); n=len(X); te=X[int(0.8*n):]; cols=[c for c in range(te.shape[1]) if te[:,c].std()>1e-6]
    if len(cols)>20: cols=[cols[i] for i in np.unique(np.linspace(0,len(cols)-1,20).astype(int))]
    sl=X[int(lo*n):int(hi*n)]; E=S.eval_windows([(f"{dn}:{c}",sl[:,c][None]) for c in cols],nper,np.random.default_rng(7),hor=768)
    x=np.concatenate([e[1] for e in E]); y=np.concatenate([e[2] for e in E])[:,:768]; grp=np.concatenate([[e[0]]*len(e[1]) for e in E]); np.savez(f,x=x,y=y,grp=grp); return x,y,grp
def make_steps(dn):
    t=ASSIGN[dn]; st,r0=R.net_step(t,0)
    return {"panda":S.panda_batch,"net":st,"ridge":lambda h:h[:,-1:]+r0(S.feats(h)).astype(np.float32)}
def ar(step,x,ecm=None,coef=0.0,mu=None):
    tr=x.astype(np.float32).copy(); preds=[]
    for j in range(6):
        p=np.clip(np.nan_to_num(step(tr[:,-512:]),nan=0.0,posinf=1e3,neginf=-1e3),-1e3,1e3).astype(np.float32)
        if ecm is not None and coef>0:
            inp=torch.tensor(np.stack([tr[:,-128:],p],-1),dtype=torch.float32)
            with torch.no_grad(): pe=ecm(inp)[...,0].numpy()
            p=p+pe*coef
        tr=np.concatenate([tr,p],1); preds.append(p)
    return np.concatenate(preds,1)
def seas_step(chain):
    c=[0]
    def f(h): j=c[0]%6; c[0]+=1; return chain[:,128*j:128*(j+1)]
    return f
def train_ecm(x,y,chain):
    tr=np.concatenate([x,chain],1); X=[];Y=[]
    for j in range(6):
        ctx=tr[:,512+128*j-128:512+128*j]; p=chain[:,128*j:128*(j+1)]; X.append(np.stack([ctx,p],-1)); Y.append((y[:,128*j:128*(j+1)]-p)[...,None])
    X=torch.tensor(np.concatenate(X),dtype=torch.float32); Y=torch.tensor(np.concatenate(Y),dtype=torch.float32)
    Y=(Y-Y.mean((0,1),keepdim=True))/(Y.std((0,1),keepdim=True)+1e-6)
    ds=torch.utils.data.TensorDataset(X,Y); ntr=int(0.7*len(ds)); g=torch.Generator().manual_seed(0); a,b=torch.utils.data.random_split(ds,[ntr,len(ds)-ntr],generator=g)
    tl=torch.utils.data.DataLoader(a,batch_size=64,shuffle=True,generator=g); vl=torch.utils.data.DataLoader(b,batch_size=64)
    m,opt,lf,sch,_=create_error_corrector(ecm="linear",input_dim=2,T=128,output_dim=1,hidden_dim=4,device="cpu",loss_type="SmoothL1"); best=None; bv=1e9
    for ep in range(100):
        m.train(); tot=0
        for xb,yb in tl: opt.zero_grad(); l=lf(m(xb),yb); l.backward(); opt.step(); tot+=l.item()*len(xb)
        sch.step(tot/len(a)); m.eval(); v=0
        with torch.no_grad():
            for xb,yb in vl: v+=lf(m(xb),yb).item()*len(xb)
        v/=len(b)
        if v<bv: bv=v; best=copy.deepcopy(m)
    best.eval(); return best,bv
def cell(rows,dn,base,Pb,x,y,grp,stepfn,ex_chains):
    f=CK+f"rows_{dn}_{base}.csv"
    if os.path.exists(f): rows.extend(pd.read_csv(f).to_dict("records")); return
    t0=time.time(); key={"B1_panda":"panda","B2_seasonal":"seas","B3_ridge":"ridge","B4_s0":"net"}[base]
    xt,yt,_=raw_windows(dn,0,0.7,40); xv,yv,_=raw_windows(dn,0.7,0.8,8)
    if key=="seas": ct=R.seas768(xt.astype(np.float64)); cv=R.seas768(xv.astype(np.float64)); ce=Pb.astype(np.float32); ST=lambda ch: seas_step(ch)
    else: ST=lambda ch,k=key: stepfn[k]
    fe=CK+f"tr_{dn}_{base}.npy"
    if key!="seas":
        ct=np.load(fe) if os.path.exists(fe) else ar(ST(None),xt); np.save(fe,ct)
    ecm,bv=train_ecm(xt,yt,ct); log(f"  {dn}/{base} ecm trained val {bv:.3f} {time.time()-t0:.0f}s")
    best=(1e9,0)
    for c in COEF:
        pv=ar(ST(cv) if key=="seas" else ST(None),xv,ecm,c) if key!="seas" else ar(seas_step(cv),xv,ecm,c)
        e=float(np.abs(pv-yv).mean()); best=min(best,(e,c))
    coef=best[1]; ev=ar(seas_step(Pb[:,:768].astype(np.float32)),x,ecm,coef) if key=="seas" else ar(ST(None),x,ecm,coef)
    r=[]; x64=x.astype(np.float64); y64=y.astype(np.float64); Pb=Pb.astype(np.float64); head=Pb[:,:384]; Cc=L.comps_from_ctx(x64)
    def proj(T): return L.arm_projection(T,Cc,Cc,"000a").astype(np.float64)
    Rt=Pb[:,384:]; Pr=proj(Rt); U=ev.astype(np.float64); Ut=U[:,384:]; Pu=proj(Ut)
    R.add(r,dn,base,"BASE",0,Pb,y64,x64,grp); R.add(r,dn,base,"UEC",coef,U,y64,x64,grp)
    for a in AF: R.add(r,dn,base,"OURS",a,np.concatenate([head,(1-a)*Rt+a*Pr],1),y64,x64,grp)
    R.add(r,dn,base,"UEC_OURS",0.4,np.concatenate([U[:,:384],0.6*Ut+0.4*Pu],1),y64,x64,grp)
    pd.DataFrame(r).to_csv(f,index=False); rows.extend(r); log(f"  {dn}/{base} coef {coef} done {time.time()-t0:.0f}s")
if __name__=="__main__":
    rows=[]
    for dn in ("electricity","traffic","solar","exchange"):
        x,y,grp,Pc,ex=R.load_group(dn); ch=R11.chains(dn,x); stepfn=make_steps(dn); log(f"[{dn}] {x.shape}")
        for b,P in (("B1_panda",Pc),("B2_seasonal",ch["B2_seasonal"]),("B3_ridge",ch["B3_ridge"]),("B4_s0",ch["B4_s0"])): cell(rows,dn,b,P,x,y,grp,stepfn,None)
        pd.DataFrame(rows).to_csv(OUT+"ls18_rows.csv",index=False)
    log("DONE")
