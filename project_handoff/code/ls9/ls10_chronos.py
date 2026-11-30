import os, sys, time, numpy as np, torch
os.environ.setdefault("SUITE_OUT","/home/claude/ls10/out"); os.environ.setdefault("HF_HOME","/home/claude/hf"); os.environ.setdefault("HF_HUB_OFFLINE","1")
torch.set_num_threads(2)
import ls10_run as R
from chronos import ChronosPipeline
M="/mnt/user-data/uploads/huggingface/hub/models--amazon--chronos-t5-small/snapshots/a971ba21945c4f1796b17a91fe69214b5f4ad472"
pipe=ChronosPipeline.from_pretrained(M,device_map="cpu",torch_dtype=torch.float32); BS=16; CD="/home/claude/ls10/out/ck/chronos/"; os.makedirs(CD,exist_ok=True)
def step(h):
    torch.manual_seed(0); f=pipe.predict(torch.tensor(np.asarray(h,np.float32)),prediction_length=128,num_samples=5); return f.median(1).values.numpy()
t0=time.time()
for g in ("weather","electricity","traffic","solar","ETT"):
    x,y,grp,Pc,ex=R.load_group(g); out=CD+f"chronos_{g}.npy"
    us=sorted(set(grp)); pick=[us[i] for i in np.unique(np.round(np.linspace(0,len(us)-1,8)).astype(int))]; sel=np.where(np.isin(grp,pick))[0]; np.save(CD+f"sel_{g}.npy",sel); x=x[sel]
    if os.path.exists(out): continue
    parts=[]
    for i in range(0,len(x),BS):
        f=CD+f"{g}_{i}.npy"
        if not os.path.exists(f):
            tr=x[i:i+BS].astype(np.float32).copy()
            for _ in range(6): ch=np.clip(np.nan_to_num(step(tr[:,-512:]),nan=0.0,posinf=1e3,neginf=-1e3),-1e3,1e3).astype(np.float32); tr=np.concatenate([tr,ch],1)
            np.save(f,tr[:,512:])
        parts.append(np.load(f)); print(f"[{g}] {min(i+BS,len(x))}/{len(x)} {time.time()-t0:.0f}s",flush=True)
    np.save(out,np.concatenate(parts))
print("DONE",flush=True)
