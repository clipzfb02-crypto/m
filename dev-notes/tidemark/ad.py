import numpy as np,pandas as pd,warnings; warnings.filterwarnings("ignore"); exec(open("an.py").read().split("g0,b0=")[0])
F=F.sort_values(["sess","k"]); res={}
d=F.copy(); d["e"]=((d.U/d.S)**2+(d.D/d.S)**2)/2
g=d.groupby(["set","sess"]).e.agg(["sum","size"])
def scale(hl,prior):
    out={}
    for s,q in g.groupby(level=0):
        n=m=0.; 
        for (a,b),r in q.iterrows(): out[b]=np.sqrt((m+prior*.95**2)/(n+prior)) ; w=.5**(1/hl); n=n*w+1; m=m*w+min(r["sum"]/r["size"],4)
    return out
for hl in ():
    for pr in (5,15,40):
        z=scale(hl,pr); print(hl,pr," | ".join(f"{n} {np.round(ll(q,q.sess.map(z).values*q.S.values),4)}" for n,q in T))
print("now"," | ".join(f"{n} {np.round(ll(q,.95*q.S.values),4)}" for n,q in T))
# machine learning for direction
try:
    from sklearn.ensemble import HistGradientBoostingClassifier as H, ExtraTreesClassifier as E
    cl=["mom30","mom60","momday","vwap","flow","flowday","pos","prevret","ret5","dpc","dph","dpl","div","t15","t60","t240","k","E","iv","dow"]
    a=tr[tr.f30!=0]
    for nm,m in (("boost",H(max_depth=3,learning_rate=.03,max_iter=150,min_samples_leaf=400,l2_regularization=5,random_state=0)),("trees",E(300,min_samples_leaf=150,max_features=.4,n_jobs=3,random_state=0))):
        m.fit(a[cl].fillna(0),a.f30)
        for n,q in T:
            q=q[q.f30!=0]; p=m.predict_proba(q[cl].fillna(0))[:,1]; s=np.where(p>.5,1,-1)*q.f30; x=s.groupby(q.sess).agg(["sum","size"]); mm=x["sum"].sum()/x["size"].sum(); se=np.sqrt(((x["sum"]-mm*x["size"])**2).sum())/x["size"].sum(); top=np.abs(p-.5)>=np.quantile(np.abs(p-.5),.8); print(nm,n,f"{50+50*mm:.1f}% t{mm/se:+.1f}  surest fifth {50+50*s[top].mean():.1f}%")
except ImportError as e: print(e)
