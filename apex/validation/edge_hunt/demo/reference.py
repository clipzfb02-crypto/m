"""Reference for the demo script: at each half-hour check long above the upper band, short below the lower, flat between. Shows it holds the same positions as test 1."""
import sys,os; E=os.environ['E']; sys.path[:0]=[E+'/review_lock']
import pandas as pd,numpy as np,myintra as m
S,_,_=m.days('NAS100'); V=[S[d] for d in sorted(S) if d in m.FULL and m.whole(S[d],960)]; Ts=list(range(600,931,30))
tr0=pd.read_pickle(E+'/review_lock/tr_t01.pkl'); held0={}
for d,k,x,s in tr0.itertuples(index=False):
    for T in range(k,x): held0[(d,T)]=s
hist=[];pc=np.nan;out=[];held={}
for x in V:
    o=x.a[0,0];cl=m.at(x,960);P=[m.at(x,T) for T in Ts]
    if len(hist)>=14:
        sg=np.mean(hist[-14:],axis=0);pos=0
        for k,T in enumerate(Ts):
            u=max(o,pc)*(1+sg[k]);l=min(o,pc)*(1-sg[k]);w=1 if P[k]>u else -1 if P[k]<l else 0;f,fm=m.fill(x,T)
            if w!=pos:
                if pos: out.append((x.d,k0,fm,pos,en,f))
                pos=w
                if w: en=f;k0=fm
        if pos: out.append((x.d,k0,960,pos,en,cl))
    hist.append([abs(p/o-1) for p in P]);pc=cl
for d,k,x,s,_,_ in out:
    for T in range(k,x): held[(d,T)]=s
print('position minutes: test 1',len(held0),'simple',len(held),'different',sum(held0.get(z)!=held.get(z) for z in set(held0)|set(held)))
q=pd.DataFrame(out,columns=['d','k','x','s','en','ex']); q['bp']=q.s*(q.ex/q.en-1)*1e4-1; q['pts']=q.s*(q.ex-q.en)-q.en*1e-4; q.to_pickle(E+'/review_lock/demo_ref.pkl')
for nm,g in(('all',q),('open',q[q.d<'2023']),('2023+',q[q.d>='2023']),('L*',q[q.d>='2025-02-04'])):
    w=g.pts>0;e=g.pts.cumsum();e2=g.bp.cumsum()/100;dd=g.groupby('d').agg(p=('pts','sum'),b=('bp','sum'))
    print(nm,len(g),'days',g.d.nunique(),'win',round(100*w.mean(),1),'pts',round(g.pts.mean(),2),'bp',round(g.bp.mean(),2),'aw',round(g.pts[w].mean(),1),'al',round(g.pts[~w].mean(),1),'worst trade',round(g.pts.min()),round(g.bp.min()),'worst day',round(dd.p.min()),round(dd.b.min()),'dd pts',round((e-e.cummax()).min()),'dd %',round((e2-e2.cummax()).min(),1),'sum pts',round(g.pts.sum()),'top5 share',round(g.bp.nlargest(5).sum()/g.bp.sum(),2),'years>0',(g.groupby(g.d.dt.year).bp.sum()>0).sum())
