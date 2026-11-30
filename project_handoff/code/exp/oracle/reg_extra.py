import numpy as np, sys
sys.path.insert(0,'/home/claude/exp')
import corrlib as cl
def _chen(x, a=35.0, b=3.0, c=28.0):
    X,Y,Z = x[:,0],x[:,1],x[:,2]
    return np.stack([a*(Y-X), (c-a)*X - X*Z + c*Y, X*Y - b*Z],1)
def _sprott_b(x):
    X,Y,Z = x[:,0],x[:,1],x[:,2]
    return np.stack([Y*Z, X-Y, 1.0-X*Y],1)
def register():
    cl.SYSTEMS["chen"] = dict(D=3, dt=0.005, lam=2.0147, kind="ode", f=_chen, max_int_dt=0.005, burn=20.0,
        ic=lambda rng,B: rng.normal(0,1,(B,3))*np.array([5.,5.,5.]) + np.array([0,0,25.0]))
    cl.SYSTEMS["sprott_b"] = dict(D=3, dt=0.05, lam=0.2028, kind="ode", f=_sprott_b, max_int_dt=0.025, burn=300.0,
        ic=lambda rng,B: rng.normal(0,1,(B,3))*0.5 + np.array([0.5,0.5,0.5]))
