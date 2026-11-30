import sys,os,time; sys.path.insert(0,'/home/claude/exp'); sys.path.insert(0,'/home/claude/diag')
import numpy as np, confirm9 as c9, readout9 as r9, corrlib as cl
root='/home/claude'; out='/home/claude/c9_test'; os.makedirs(out,exist_ok=True)
reg=c9.build_registry(root); import collections
print(len(reg), collections.Counter((r['stratum'],r['split']) for r in reg))
bank=c9.pretrain_bank(reg,root,traj_per_level=2); print('bank',bank.shape)
cor=c9.train_pretrain_corrector(bank[:200],60,ck_path=None)
va=c9.val_array(reg,root,max_series=1)[:3]; print('val',va.shape)
def stub(ctx): m=ctx.mean(1,keepdims=True); return (0.8*(ctx[:,-128:,:]-m)+m).astype(np.float32)
c9.SIG1=(2.0,); c9.SIG2=(3.0,); c9.KEYS=(16,32)
sel=c9.select_all(stub,cor,bank[:200],va)
kn_cw=c9.fit_knn_cw(bank[:200],sel['key'],n_lib=3000)
md=[b for b in [bank]]  # md: D=3 library
b3=np.concatenate([np.load(r['path'])['X'][:2] for r in reg if r['split']=='pretrain' and r['stratum']=='chaotic' and r['D']==3][:6]); knn_md=cl.KNNAnalog(3,128,key_len=sel['key'],n_lib=3000).fit(cl.Windows(b3,128,32,128,6))
pick=[r for r in reg if r['split']=='test' and r['stratum']=='chaotic' and r['level']==3][:2]+[r for r in reg if r['stratum']=='regular' and r['split']=='test'][:1]+[r for r in reg if r['stratum']=='real'][:1]
for r in pick: c9.run_one(r,stub,cor,sel,bank,kn_cw,knn_md,out,with_validity=True)
rows,v=r9.report(out,sel)
