import numpy as np,pandas as pd,warnings; warnings.filterwarnings("ignore"); from scipy.stats import norm; from scipy.optimize import minimize
F=pd.read_pickle("F.pkl").reset_index(drop=True); F=F[F.left>.08]
tr=F[F.sess<"2025-01-01"]; va=F[(F.sess>="2025-01-01")&(F["set"]=="A")]; te=F[F["set"]!="A"]
T=[("train",tr),("2025",va),("2026",te)]
P2=lambda d,s:2*(1-norm.cdf(d/s))
def ll(d,s,tab=False):
    L=[];B=[]
    for k in (.2,.35,.5,.8,1.2,1.7):
        a=k*d.S.values
        p=np.clip(P2(a,s),1e-4,1-1e-4)
        for y in (d.U.values>=a,d.D.values>=a):
            L.append(-(y*np.log(p)+(1-y)*np.log(1-p))); B.append((p-y)**2)
    return np.mean(L),np.mean(B)
def X(d,full):
    z=[np.ones(len(d))]
    if full: z+=[np.log(d.R/d.V/d.E),np.log(d.rl/d.V/d.pr+1e-3),d.E,np.log(d.R/d.V/d.E)*d.E,np.log((d.iv/100)**2/252/d.V),np.abs(d["div"])*10,(d.dow==4)*1.,(d.dow==0)*1.,np.minimum(np.abs(d.momday),3),d.E**2]
    return np.column_stack(z)
def fit(d,full):
    M=X(d,full); m0=M.mean(0); sd=M.std(0); m0[0]=0; sd[0]=1; M=(M-m0)/sd; S=d.S.values; u=np.r_[d.U/S,d.D/S]; MM=np.r_[M,M]
    def f(b):
        e=MM@b; w=u**2*np.exp(-2*e); return np.mean(e+w/2)+1e-3*np.sum(b[1:]**2), (MM*(1-w)[:,None]).mean(0)+2e-3*np.r_[0,b[1:]]
    r=minimize(f,np.zeros(M.shape[1]),jac=True,method="BFGS"); return lambda q:q.S.values*np.exp((X(q,full)-m0)/sd@r.x),r.x
g0,b0=fit(tr,False); g1,b1=fit(tr,True); print("scale only",np.exp(b0).round(3)); print("full",b1.round(3))
for n,d in T:
    print(n,"now(.95)",np.round(ll(d,.95*d.S.values),4),"| S",np.round(ll(d,d.S.values),4),"| scale",np.round(ll(d,g0(d)),4),"| full",np.round(ll(d,g1(d)),4),"| VXN only",np.round(ll(d,d.c.values*d.iv.values/100/252**.5*np.sqrt(d.left.values)),4))
# calibration table
for n,d in T:
    a=[]
    for k in (.12,.2,.3,.45,.7,1,1.5): a.append((k,round(P2(k,.95),3),round(((d.U>=k*d.S).mean()+(d.D>=k*d.S).mean())/2,3)))
    print(n,a)
# direction: one clue at a time, correlation with which side is touched first
cl=["mom30","mom60","momday","vwap","flow","flowday","pos","prevret","ret5","dpc","dph","dpl","div","t15","t60","t240"]
print("\nclue: accuracy of sign(clue) for the first side touched at 0.3S; day-clustered t")
def acc(d,c,y="f30"):
    q=d[(d[y]!=0)]; s=np.sign(q[c]-(0 if c not in("pos",) else 0))*q[y]; s=s[s!=0]; g=pd.DataFrame({"s":s,"d":q.sess[s.index]}).groupby("d").s.agg(["sum","size"]); m=g["sum"].sum()/g["size"].sum(); se=np.sqrt(((g["sum"]-m*g["size"])**2).sum())/g["size"].sum(); return 50+50*m,m/se
for c in cl: print(f"{c:8s}"," | ".join(f"{n} {acc(d,c)[0]:.1f}% t{acc(d,c)[1]:+.1f}" for n,d in T))
from numpy.linalg import lstsq
def Z(d): return np.clip(d[cl].fillna(0).values.astype(float),-3,3)
def logit(d,lam):
    q=d[d.f30!=0]; A=Z(q); m=A.mean(0); s=A.std(0)+1e-9; A=np.c_[np.ones(len(q)),(A-m)/s]; y=q.f30.values
    f=lambda b:(np.mean(np.log1p(np.exp(-y*(A@b))))+lam*np.sum(b[1:]**2),-(A*(y/(1+np.exp(y*(A@b))))[:,None]).mean(0)+2*lam*np.r_[0,b[1:]])
    r=minimize(f,np.zeros(A.shape[1]),jac=True,method="BFGS").x; return lambda d:np.c_[np.ones(len(d)),(Z(d)-m)/s]@r,r
for lam in (.003,.03,.3):
    h,b=logit(tr,lam)
    print("all clues together, lam",lam," | ".join(f"{n} {acc(d.assign(z=h(d)),'z')[0]:.1f}% t{acc(d.assign(z=h(d)),'z')[1]:+.1f}" for n,d in T))
