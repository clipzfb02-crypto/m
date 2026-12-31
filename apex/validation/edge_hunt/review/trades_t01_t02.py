import sys,os; E=os.environ['E']; sys.path[:0]=[E+'/review_lock']
import pandas as pd,numpy as np,myintra as m
S,_,_=m.days('NAS100')
for t in('t01','t02'):
    tr=pd.read_pickle(E+f'/review_lock/tr_{t}.pkl'); r=[]
    for d,k,x,s in tr.itertuples(index=False):
        D=S[d]; en=m.fill(D,k)[0]; ex=m.at(D,960) if x==960 else m.fill(D,x)[0]; r.append((d,s*(ex/en-1)*1e4-1,s*(ex-en)-en*1e-4,s))
    q=pd.DataFrame(r,columns=['d','bp','pts','s'])
    for nm,g in(('open',q[q.d<'2023']),('2023+',q[q.d>='2023']),('L*',q[q.d>='2025-02-04'])):
        w=g[g.pts>0]; l=g[g.pts<=0]; e=g.pts.cumsum(); y=g.groupby(g.d.dt.year).bp.sum()/100
        print(t,nm,len(g),'bp',round(g.bp.mean(),2),'win%',round(100*len(w)/len(g),1),'pts/trade',round(g.pts.mean(),2),'avgwin',round(w.pts.mean(),1),'avgloss',round(l.pts.mean(),1),'maxDD pts',round((e-e.cummax()).min()),'years%',y.round(1).to_dict())
