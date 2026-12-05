"""K3 T3 diagnostic: exhaustive on/off search over the write sites that PineTS 0.13.1 may round to 10 decimals (SGD prototype). Prints the combinations closest to the PineTS output."""
import json, os, sys, itertools
import numpy as np
sys.argv=['x']
HERE='/home/user/m/apex/validation/python/kb/K3_machine_learning'
OUT=HERE+'/out'; W=OUT+'/t3_work'
P=json.load(open(OUT+'/t3_params.json'))
o=json.load(open(W+'/diag_sgd.out.json'))
Fpi=np.column_stack([np.array([np.nan if v is None else v for v in o[f'd_f{j}']],float) for j in range(1,5)])
pp=np.array([np.nan if v is None else v for v in o['p_sgd']],float)
cd=json.load(open(W+'/candles_full.json')); c=np.array([q['close'] for q in cd]); n=len(c)
mu,sd=np.array(P['mu']),np.array(P['sd']); H=P['H']; valid=np.isfinite(Fpi).all(1)
R=lambda x: float(np.round(x,10))
I=lambda x: x
def sim(rz,re,rg,rG,rw):
    wv,Gv=np.zeros(5),np.ones(5); ps=np.full(n,np.nan)
    for t in range(n):
        if t>=H and valid[t-H]:
            xo=np.r_[1.0,(Fpi[t-H]-mu)/sd]; yv=1.0 if c[t]>c[t-H] else 0.0
            zo=0.0
            for j in range(5): zo=rz(zo+wv[j]*xo[j])
            e=re(1.0/(1.0+np.exp(-zo))-yv)
            for j in range(5):
                gj=rg(e*xo[j]+1e-4*wv[j]); Gv[j]=rG(Gv[j]+gj*gj); wv[j]=rw(wv[j]-0.05/np.sqrt(Gv[j])*gj)
        if valid[t]:
            xc=np.r_[1.0,(Fpi[t]-mu)/sd]; z=0.0
            for j in range(5): z=rz(z+wv[j]*xc[j])
            ps[t]=R(1.0/(1.0+np.exp(-z)))
    m=np.isfinite(ps)&np.isfinite(pp); return float(np.max(np.abs(ps[m]-pp[m])))
for combo in itertools.product([I,R],repeat=5):
    print([f is R for f in combo], sim(*combo))
