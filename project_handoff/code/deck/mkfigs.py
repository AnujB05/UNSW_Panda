import numpy as np, glob, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#555','axes.labelcolor':'#222','xtick.color':'#333','ytick.color':'#333','axes.grid':True,'grid.color':'#e3e3e3','grid.linewidth':0.6,'axes.axisbelow':True,'figure.dpi':200})
OR,BL,GR='#D55E00','#0072B2','#595959'
out='figs/'
# ---- F1 chaos: two Lorenz trajectories, initial difference 1e-6
def lor(t,s,sg=10,r=28,b=8/3): return [sg*(s[1]-s[0]), s[0]*(r-s[2])-s[1], s[0]*s[1]-b*s[2]]
lam=0.9053
t=np.linspace(0,40,4001)
a=solve_ivp(lor,(0,40),[1,1,20],t_eval=t,rtol=1e-11,atol=1e-12,method='DOP853')
b=solve_ivp(lor,(0,40),[1+1e-6,1,20],t_eval=t,rtol=1e-11,atol=1e-12,method='DOP853')
# burn-in not needed for illustration
d=np.linalg.norm(a.y-b.y,axis=0)
fig,ax=plt.subplots(1,2,figsize=(10,3.6),gridspec_kw={'width_ratios':[1.15,1]})
ax[0].plot(t*lam,a.y[0],color=BL,lw=1.3,label='trajectory A')
ax[0].plot(t*lam,b.y[0],color=OR,lw=1.3,label='trajectory B (start differs by $10^{-6}$)')
ax[0].set_xlabel('time (Lyapunov times, $\\lambda_1 t$)'); ax[0].set_ylabel('Lorenz $x$')
ax[0].set_title('Two nearly identical starts separate',fontsize=11,loc='left')
ax[0].legend(frameon=False,fontsize=9,loc='upper left',ncol=1)
ax[0].set_xlim(0,36); ax[0].set_ylim(-30,38)
ax[1].semilogy(t*lam,d,color=GR,lw=1.3,label='distance between A and B')
tt=t*lam; ax[1].semilogy(tt,1e-6*np.exp(tt),color=BL,lw=1.2,ls='--',label='$10^{-6}\\,e^{\\lambda_1 t}$')
ax[1].axhline(np.linalg.norm(a.y,axis=0).std()*1.6,color=OR,lw=1,ls=':')
ax[1].annotate('attractor size:\nerror cannot grow past this',xy=(24,25),xytext=(22,2e-4),color=OR,fontsize=9,ha='left',arrowprops=dict(arrowstyle='->',color=OR,lw=0.9))
ax[1].set_xlabel('time (Lyapunov times)'); ax[1].set_ylabel('distance')
ax[1].set_title('Error grows exponentially, then saturates',fontsize=11,loc='left')
ax[1].legend(frameon=False,fontsize=9,loc='lower right'); ax[1].set_xlim(0,36); ax[1].set_ylim(1e-7,1e2)
fig.text(0.01,0.005,'Illustrative Lorenz-63 simulation ($\\sigma$=10, $\\rho$=28, $\\beta$=8/3), not Panda output.',fontsize=8,color='#555')
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(out+'chaos.png'); plt.close(fig)
# ---- F4/F6 results bars
S=['Lorenz-63','Halvorsen','Chen','Rössler','Lorenz ρ=40','Sprott-B']
pk=[17.012,12.838,10.929,3.982,14.770,12.942]; ck=[1.002,0.077,1.901,0.346,2.060,1.676]; rk=[0.60,0.04,0.20,0.10,1.69,1.12]
ps=[0.156,0.060,0.270,0.628,0.204,0.298]; cs=[0.822,0.941,0.767,0.937,0.785,0.818]
x=np.arange(6); w=0.36
fig,ax=plt.subplots(figsize=(10,3.9))
b1=ax.bar(x-w/2,pk,w,color=OR,label='Panda'); b2=ax.bar(x+w/2,ck,w,color=BL,label='Panda + corrector')
for i in range(6): ax.plot([x[i]-w,x[i]+w],[rk[i]]*2,color=GR,lw=2,solid_capstyle='butt',label='real-data level' if i==0 else None)
ax.set_yscale('log'); ax.set_ylim(0.02,40); ax.set_xticks(x); ax.set_xticklabels(S); ax.set_ylabel('tail KL (lower is better, log scale)')
for i in range(6):
    ax.text(x[i]-w/2,pk[i]*1.12,f'{pk[i]:.1f}',ha='center',fontsize=9,color='#222'); ax.text(x[i]+w/2,ck[i]*1.12,f'{ck[i]:.2f}' if ck[i]<1 else f'{ck[i]:.1f}',ha='center',fontsize=9,color='#222')
ax.legend(frameon=False,ncol=3,loc='upper right',fontsize=10); ax.grid(axis='x',visible=False)
fig.tight_layout(); fig.savefig(out+'tailkl.png'); plt.close(fig)
fig,ax=plt.subplots(figsize=(10,3.6))
ax.bar(x-w/2,ps,w,color=OR,label='Panda'); ax.bar(x+w/2,cs,w,color=BL,label='Panda + corrector')
ax.axhline(1,color=GR,lw=1.5,ls='--'); ax.text(5.55,1.02,'real = 1',color=GR,fontsize=9,ha='right',va='bottom')
for i in range(6):
    ax.text(x[i]-w/2,ps[i]+0.02,f'{ps[i]:.2f}',ha='center',fontsize=9); ax.text(x[i]+w/2,cs[i]+0.02,f'{cs[i]:.2f}',ha='center',fontsize=9)
ax.set_xticks(x); ax.set_xticklabels(S); ax.set_ylim(0,1.15); ax.set_ylabel('tail std ratio (1 = real swing size)')
ax.legend(frameon=False,ncol=2,loc='upper left',fontsize=10); ax.grid(axis='x',visible=False)
fig.tight_layout(); fig.savefig(out+'stdratio.png'); plt.close(fig)
# ---- F5 per-block KL from npz
A='/mnt/user-data/attachments/d75b6390-19f1-5258-a4ab-e4ce7235d0c8/'
names=['lorenz63','halvorsen14','chen','rossler','lorenz_r40','sprott_b']
fig,axs=plt.subplots(2,3,figsize=(10,5.2),sharex=True)
for ax,n,t in zip(axs.ravel(),names,S):
    d=np.load(glob.glob(A+f'*-{n}.npz')[0])
    kp=d['panda|kl_blocks']; kc=d['panda+ode#0|kl_blocks']; kr=d['real|kl_blocks']
    xb=(np.arange(kp.shape[1])+0.5)*512
    for arr,c,l in ((kp,OR,'Panda'),(kc,BL,'Panda + corrector'),(kr,GR,'real')):
        ax.plot(xb,np.nanmean(arr,0),color=c,lw=1.8 if l!='real' else 1.3,ls='--' if l=='real' else '-',marker='o',ms=3.5,label=l)
    ax.set_title(t,fontsize=11,loc='left')
    if n in('lorenz63',): ax.legend(frameon=False,fontsize=8.5,loc='upper left')
    ax.set_ylim(bottom=0)
for ax in axs[1]: ax.set_xlabel('steps into rollout')
for ax in axs[:,0]: ax.set_ylabel('KL per 512-step block')
fig.text(0.01,0.003,'Corrector arm here uses the first-run $\\sigma_0$=1.0 setting (not the validation-selected $\\sigma_0$ of the tail-KL table).',fontsize=8,color='#555')
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig(out+'blocks.png'); plt.close(fig)
print('ok', [round(float(np.nanmean(np.load(glob.glob(A+f'*-{n}.npz')[0])['panda+ode#0|kl_blocks'][:, -1])),2) for n in names])
