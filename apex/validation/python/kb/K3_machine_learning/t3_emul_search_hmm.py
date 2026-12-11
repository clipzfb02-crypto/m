"""K3 T3 diagnostic: exhaustive on/off search over the write sites that PineTS 0.13.1 may round to 10 decimals (HMM prototype). Prints the combinations closest to the PineTS output."""
import json, itertools
import numpy as np
HERE='/home/user/m/apex/validation/python/kb/K3_machine_learning'
OUT=HERE+'/out'; W=OUT+'/t3_work'
P=json.load(open(OUT+'/t3_params.json')); hp=P['hmm']
o=json.load(open(W+'/diag_hmm.out.json'))
g=lambda k: np.array([np.nan if v is None else v for v in o[k]],float)
Z=np.column_stack([g('d_o1'),g('d_o2')]); pp=g('p_highvol'); n=len(pp)
mean,var,A,pi=np.array(hp['means']),np.array(hp['var']),np.array(hp['A']),np.array(hp['pi'])
R=lambda x: float(np.round(x,10)); I=lambda x: x
import math
def sim(rl,rmx,re,rq,rs,ra):
    a=None; out=np.full(n,np.nan)
    for t in range(n):
        if not np.all(np.isfinite(Z[t])): continue
        l=[rl(-0.5*(math.log(2*math.pi*var[s,0])+math.log(2*math.pi*var[s,1])+(Z[t,0]-mean[s,0])*(Z[t,0]-mean[s,0])/var[s,0]+(Z[t,1]-mean[s,1])*(Z[t,1]-mean[s,1])/var[s,1])) for s in (0,1)]
        mx=rmx(max(l)); e0,e1=re(math.exp(l[0]-mx)),re(math.exp(l[1]-mx))
        q0=rq(pi[0] if a is None else a[0]*A[0,0]+a[1]*A[1,0]); q1=rq(pi[1] if a is None else a[0]*A[0,1]+a[1]*A[1,1])
        s_=rs(q0*e0+q1*e1); a=(ra(q0*e0/s_),ra(q1*e1/s_)); out[t]=a[hp['hi']]
    m=np.isfinite(out)&np.isfinite(pp); return float(np.max(np.abs(out[m]-pp[m])))
res=[]
for combo in itertools.product([I,R],repeat=6):
    res.append(([f is R for f in combo], sim(*combo)))
res.sort(key=lambda r:r[1])
for r in res[:4]: print(r)
