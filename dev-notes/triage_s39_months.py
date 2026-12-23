"""Weekly case S39 (VALIDATION_PLAN DEV-105 e): monthly targets of the script against months rebuilt from 60-minute bars. W = folder of a stress run."""
import json,sys,datetime as dt
W="/tmp/claude-0/s/987778301120/scratchpad/supp/res39"; sid="S39_tf_weekly_btc"; O="/home/user/m/apex/validation/stress/out/"+sid
p=json.load(open(W+"/apex/"+sid+".json"))["full"]["plots"]; r=json.load(open(W+"/apex_py/"+sid+".json"))["full"]["plots"]
C=json.load(open(O+".json")); L=json.load(open(O+".lower60.json"))
g=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc)
M={}
for b in L:
    k=g(b["openTime"]).strftime("%Y-%m"); m=M.setdefault(k,[b["open"],b["high"],b["low"],b["close"]]); m[1]=max(m[1],b["high"]); m[2]=min(m[2],b["low"]); m[3]=b["close"]
ks=sorted(M); print("months",len(ks),ks[0],ks[-1],"weekly bars",len(C))
K=["side","kind","src","price","ce","st","formT","pPrior"]; ser=lambda q,k:q["t5 T "+k]
import collections
agree=0; diff=[]; mon=[]
for i in range(len(C)):
    a=[ser(p,k)[i] for k in K]; b=[ser(r,k)[i] for k in K]
    dd=any((x is None)!=(y is None) or (x is not None and abs(x-y)>1e-6*max(1,abs(x))) for x,y in zip(a[:4],b[:4]))
    if dd: diff.append((i,a,b))
    if a[2]==2: mon.append((i,a))
print("differing bars",len(diff),"src of P's target there",collections.Counter(a[2] for _,a,_ in diff),"src of R's",collections.Counter(b[2] for *_,b in diff))
print("bars where P shows a src-2 target",len(mon),"of which differ",len({i for i,_ in mon}&{i for i,*_ in diff}))
bad=0; seen=set()
for i,a in mon:
    t=a[6]; t=t if t>1e11 else t*60000; k=g(t).strftime("%Y-%m"); j=ks.index(k) if k in M else None
    if (a[3],k,a[1]) in seen: continue
    seen.add((a[3],k,a[1])); c=[]
    if j is not None:
        c=[("high",M[k][1]),("low",M[k][2])]
        for n in(-1,1):
            if 0<=j+n<len(ks): c+=[(f"high{n:+d}",M[ks[j+n]][1]),(f"low{n:+d}",M[ks[j+n]][2])]
    hit=[n for n,v in c if abs(v-a[3])<=0.0051]
    closed=g(C[i]["openTime"]+7*864e5)
    if not hit: bad+=1
    print(i,g(C[i]["openTime"]).date(),"kind",a[1],"formed",k,"price",a[3],"= month",hit or c)
print("unexplained",bad)
print("-- part-filled gaps: edge must be the deepest weekly print since the gap's third month closed")
for i,k,bull in((80,"2017-05",True),(280,"2021-02",True),(291,"2021-05",False)):
    j=ks.index(k); lo,hi=(M[ks[j-1]][1],M[ks[j+1]][2]) if bull else (M[ks[j+1]][1],M[ks[j-1]][2])
    y,m=map(int,ks[j+2].split("-")); t0=dt.datetime(y,m,1,tzinfo=dt.timezone.utc)
    B=[(c["low"] if bull else c["high"]) for n,c in enumerate(C[:i+1]) if g(c["openTime"])>=t0 or g(c["openTime"]+6*864e5)>=t0]
    e=min(B) if bull else max(B); pr=p["t5 T price"][i]
    print(k,"gap",lo,hi,"deepest print",e,"P edge",pr,"OK" if abs(pr-e)<=0.0051 and lo<pr<hi else "DIFF")
