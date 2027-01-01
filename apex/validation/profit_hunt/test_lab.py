import numpy as np,pandas as pd,lab,time
# 1. hand cases on made up bars
def mk(rows):
    n=len(rows); a=np.array(rows,float); u=np.arange(n)+27000000//1440*1440+600; lab._c["NAS"]=(u,a[:,0],a[:,1],a[:,2],a[:,3],u); lab.WARM=pd.Timestamp("1900"); return lab.bars("NAS",1)
b=mk([[100,100,100,100],[100,101,99.5,100.5],[100.5,103,98,102],[102,105,101,104],[97,98,90,91],[91,92,90,91]])
S=lambda **k: pd.DataFrame([dict(i=0,d=1,**k)]); g=lambda **k: lab.run(b,S(**k),cost=0).iloc[0]
assert (g(stop=99,target=102).why,g(stop=99,target=102).ex)==(1,99)                        # both in one bar = stop
assert g(stop=97.5,target=102).ex==102 and g(stop=97.5,target=102).why==2
assert g(stop=97.5).ex==97                                                                   # gap through the stop = open
r=g(stop=90.5,limit=98.5,expm=5); assert r.px==98.5 and r.ex==90.5
assert len(lab.run(b,S(stop=97,limit=98,expm=2),cost=0))==0                                  # low only equal to the limit = no fill
assert g(stop=97.5,maxm=2).ex==102 and g(stop=97.5,maxm=2).why==3
r=g(stop=97.5,trail=2.0); assert (r.ex,r.why)==(99.0,1), r      # high 101 minus 2 = 99, active from the next bar, which trades at 98
r=g(stop=97.5,be=1.0); assert r.ex==97
assert lab.run(b,pd.DataFrame([dict(i=0,d=-1,stop=106.,target=95.)]),cost=0).iloc[0].ex==95
x=lab.run(b,pd.DataFrame([dict(i=0,d=1,stop=99.,target=102.),dict(i=1,d=1,stop=90.,target=104.)]),cost=0); assert len(x)==2 or len(x)==1
print("hand cases ok"); lab._c.clear()
# 2. real clock checks, 3. pure noise must give about minus cost, 4. a planted edge must be found
t0=time.time()
for k in("NAS","XAU","DAX","SPX"):
    b=lab.bars(k,60); v=(b.h/b.l-1).groupby(b.m//60).mean()*1e4; cnt=b.groupby(b.m//60).size(); print(k,"bars per hour",cnt.to_dict()); print("   range bp",v.round(0).astype(int).to_dict())
print("load s",round(time.time()-t0,1)); lab.WARM=pd.Timestamp("2011-01-03"); b=lab.bars("NAS",5); rng=np.random.default_rng(0)
res=[]
for q in range(20):
    i=np.sort(rng.choice(np.arange(500,len(b)-500),3000,replace=False)); d=rng.choice([-1,1],3000); c=b.c.values[i]; w=c*.002; T=lab.run(b,pd.DataFrame(dict(i=i,d=d,stop=c-d*w,target=c+d*w)),one=False); r=lab.score(T,"noise","selftest",log=False,show=q==0); res.append((r["aR"],r["t"]))
r=np.array(res); print("noise: mean R %.3f (cost is %.3f), t spread %.2f"%(r[:,0].mean(),-1/20,r[:,1].std()))
i=np.sort(rng.choice(np.arange(500,len(b)-500),3000,replace=False)); c=b.c.values; fut=np.sign(c[i+12]-c[i]); d=np.where(rng.random(3000)<.1,fut,rng.choice([-1,1],3000)).astype(int); d[d==0]=1; w=c[i]*.002
lab.score(lab.run(b,pd.DataFrame(dict(i=i,d=d,stop=c[i]-d*w,target=c[i]+d*w)),one=False),"planted 10% knowledge of the next hour","selftest",log=False)
def leak(m,cut): b=lab.bars(m,5,cut); c=b.c.values; i=np.flatnonzero(np.r_[c[1:]>c[:-1]*1.002,False]); return b,pd.DataFrame(dict(i=i,d=1,stop=c[i]*.998))
def fair(m,cut): b=lab.bars(m,5,cut); c=b.c.values; i=np.flatnonzero(np.r_[False,c[1:]>c[:-1]*1.002]); return b,pd.DataFrame(dict(i=i,d=1,stop=c[i]*.998))
def leak2(m,cut): b=lab.bars(m,5,cut); dh=b.groupby("day").h.transform("max").values; c=b.c.values; i=np.flatnonzero(c>=dh*.9995); return b,pd.DataFrame(dict(i=i,d=-1,stop=c[i]*1.002))
print("lookahead check: fair",lab.lookahead(fair,"NAS"),"leaks",lab.lookahead(leak,"NAS"),lab.lookahead(leak2,"NAS"),"s",round(time.time()-t0,1))
