import sys; sys.path.insert(0,'.')
from cal import *
import pickle
Y=pickle.load(open("abc.pkl","rb"))[2]
d=L("NQF_1d.json"); d.index=pd.DatetimeIndex(d.index.date)
x=pd.read_csv("vxn.csv",index_col=0,parse_dates=True).iloc[:,0]; v=pd.read_csv("../flow/raw/VIX.csv"); v.index=pd.to_datetime(v.DATE); v=v.CLOSE
g=Y.groupby("sess"); c17=g.close.last(); c16=Y[Y.m<1320].groupby("sess").close.last(); o18=g.open.first(); o930=Y[Y.m>=930].groupby("sess").open.first()
T=[("Nov25","2026-11-25",None,26867.9),("Nov30","2026-11-30",26765,None),("Dec3","2026-12-03",27322.3,None),("Dec2","2026-12-02",27484.3,None),("Dec11","2026-12-11",26014.5,26487.5),("Dec16","2026-12-16",25744.4,26262.1),("Dec17","2026-12-17",26520,27056)]
for n,s,m,u in T:
    s=pd.Timestamp(s); p=c17.index[c17.index<s][-1]; dd=d.close[d.index<s]
    print(n,"mid",m,"top",u,"| c16",c16[p],"c17",c17[p],"daily",dd.iloc[-1],"o18",o18.get(s),"o930 prev",o930.get(p),"| VXN",x[x.index<s].iloc[-3:].tolist()[::-1], "VIX",v[v.index<s].iloc[-2:].tolist()[::-1])
    if u:
        for rn,r in (("c16",c16[p]),("c17",c17[p]),("daily",dd.iloc[-1]),("mid",m)):
            if r: print("    ",rn,[round(u-r*(1+q/100/252**.5),1) for q in x[x.index<s].iloc[-3:].tolist()[::-1]])
r=(x/v).dropna(); print("VXN/VIX last yr",r.iloc[-250:].median(),"5y",r.iloc[-1250:].median())
