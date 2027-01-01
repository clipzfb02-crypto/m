# one row per half-hour mark: forecast inputs, clues for direction, and what price did until 16:00
import sys,os; os.chdir(".."); sys.path.insert(0,"."); import pickle,numpy as np,pandas as pd; from cal import sess
A,B,Y=pickle.load(open("abc.pkl","rb")); x=pd.read_csv("vxn.csv",index_col=0,parse_dates=True).iloc[:,0]
PROF=np.array([18.8,6.1,7.7,6.2,10.7,7.5,6.4,6.8,5.3,3.8,3.6,3.3,4.2,3.6,5.3,5.6,8.9,7.2,17.7,13.2,17.3,10.4,9.5,8.3,9.3,9.2,13.1,11.3,15.2,49.2,19.8,127.8,94.7,66.1,50.3,42.7,36.2,33.4,36.7,32.5,36.7,36.0,33.2,49.5,36.8,8.8])/1000
CUM=np.r_[0,np.cumsum(PROF)]
def rows(d,name):
    pv,day=sess(d); ld=day.dv; d1=ld.shift(1); d5=ld.rolling(5,min_periods=5).mean().shift(1); d22=ld.rolling(22,min_periods=10).mean().shift(1)
    d=d.copy(); e20={}
    o=d[["open","high","low","close","volume"]].copy(); o.index=d.index
    def tr(rule):
        # trend votes of the last closed candle
        g=o.copy(); k=((g.index.tz_localize(None)+pd.Timedelta(hours=6)).floor(rule)); c=g.close.groupby(k).last(); e=c.ewm(span=20,adjust=False).mean()
        v=np.sign(np.where(c>e,1,-1)+np.where(e>e.shift(3),1,-1)+np.where(c>c.shift(10),1,-1)); return pd.Series(v,index=c.index).shift(1).reindex(k).values
    T={n:tr(r) for n,r in (("t15","15min"),("t60","60min"),("t240","240min"))}
    for n in T: d[n]=T[n]
    out=[]; prevret=np.log(day.c/day.c.shift()).shift(1); pc=day.c16.shift(1); ph=day.h.shift(1); pl=day.l.shift(1); ret5=np.log(day.c/day.c.shift(5)).shift(1)
    for s,g in d.groupby("sess"):
        if len(g)<250 or not np.isfinite(d22.get(s,np.nan)) : continue
        iv=x[x.index<s]
        if len(iv)<2: continue
        V=np.exp(.6035+.1347*np.log(d1[s])+.3158*np.log(d5[s])+.1055*np.log(d22[s])+.5546*np.log((iv.iloc[-1]/100)**2/252))
        m=g.m.values; h=g.high.values; l=g.low.values; c=g.close.values; op=g.open.values; v=g.volume.values
        rng=np.maximum(h-l,1e-9); dl=v*(2*c-h-l)/rng; R=0; cv=np.cumsum(v); vw=np.cumsum((h+l+c)/3*v)/np.maximum(cv,1)
        for k in range(1,43):
            i=np.searchsorted(m,k*30)-1
            if i<3 or m[i]<k*30-10: continue
            b=(m>=(k-1)*30)&(m<k*30)
            if b.any(): R+=np.log(h[b].max()/l[b].min())**2/(4*np.log(2)); rl=np.log(h[b].max()/l[b].min())**2/(4*np.log(2))
            f=(m>=k*30)&(m<1320)
            if f.sum()<4: continue
            fu=h[f].max()-c[i]; fd=c[i]-l[f].min(); E=CUM[k]; left=1-E
            vD=V*(R/V+.5)/(E+.5); S=c[i]*np.sqrt(vD*left)
            H=h[f]; L=l[f]; r=[]
            for q in (.2,.3,.45):
                a=q*S; iu=np.argmax(H>=c[i]+a) if fu>=a else 10**6; idn=np.argmax(L<=c[i]-a) if fd>=a else 10**6
                r.append(0 if iu==idn else 1 if iu<idn else -1)
            n6=max(0,i-5); n12=max(0,i-11)
            out.append(dict(sess=s,k=k,c=c[i],V=V,R=R,E=E,left=left,S=S,rl=rl,pr=PROF[k-1],iv=iv.iloc[-1],div=np.log(iv.iloc[-1]/iv.iloc[-2]),
                U=fu,D=fd,C=c[f][-1]-c[i],f20=r[0],f30=r[1],f45=r[2],
                mom30=(c[i]-c[n6])/S,mom60=(c[i]-c[n12])/S,momday=(c[i]-op[0])/S,vwap=(c[i]-vw[i])/S,flow=dl[n12:i+1].sum()/max(v[n12:i+1].sum(),1),flowday=dl[:i+1].sum()/max(cv[i],1),
                pos=(c[i]-l[:i+1].min())/max(h[:i+1].max()-l[:i+1].min(),1e-9)*2-1,prevret=prevret[s]/np.sqrt(V),ret5=ret5[s]/np.sqrt(V),dpc=(c[i]-pc[s])/S,
                dph=(c[i]-ph[s])/S,dpl=(c[i]-pl[s])/S,t15=g.t15.values[i],t60=g.t60.values[i],t240=g.t240.values[i],dow=s.dayofweek))
    q=pd.DataFrame(out); q["set"]=name; return q
F=pd.concat([rows(A,"A"),rows(B,"B"),rows(Y,"Y")]); F=F[np.isfinite(F.S)]; F.to_pickle("lab/F.pkl"); print(F.groupby("set").agg(n=("S","size"),days=("sess","nunique"),a=("sess","min"),b=("sess","max")))
