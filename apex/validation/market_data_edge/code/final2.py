"""Written before any helper result. Gate on train; with "open", ONE run on fresh data (Jun-Dec 2026: Nasdaq perp scaled to NQ until 23 Oct, NQ futures after).
Verdict on the two fresh files pooled: average R (or edge) > 0, one-sided weekly bootstrap, Holm 5% over everything opened."""
import sys,glob,importlib.util,os,numpy as np,pandas as pd
S=sys.argv[1]; sys.dont_write_bytecode=True; sys.path.insert(0,S+"/lab"); import z
df=z.load(); ok=[]
def mod(f): sp=importlib.util.spec_from_file_location("r",f); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m,os.path.basename(f)[:-3]
def yrs(q): return all(str(y) in map(str,q["years"]) and {str(a):b for a,b in q["years"].items()}[str(y)]>0 for y in(2023,2024,2025))
for f in sorted(glob.glob(S+"/lab/rules/*.py")):
    m,k=mod(f); O={a:b for a,b in m.OPTS.items() if a=="flat"}
    try: z.causal(df,m.rule); c=True
    except Exception as e: c=False; print(k,"CAUSAL FAIL",repr(e)[:100])
    q=z.report(df,z.trades(df,m.rule,**O),False)
    if q["n"]<5: print(k,"no trades"); continue
    fl=z.report(df,z.trades(df,m.rule,flip=True,**O),False); y=dict(q,years={a:b[1] for a,b in q["years"].items()}); g=c and q["n"]>=200 and q["R99"][0]>0 and yrs(y) and q["avgR"]>fl.get("avgR",0); print(k,"PASS" if g else "no",q,"flip",fl.get("avgR"))
    if g: ok.append(("rule",k,m.rule,O))
print("base accuracy",z.hit(df,np.ones(len(df)),False))
for f in sorted(glob.glob(S+"/lab/picks/*.py")):
    m,k=mod(f); a=np.asarray(m.keep(df)).astype(bool); c=all((np.asarray(m.keep(df.iloc[:n].copy())).astype(bool)==a[:n]).all() for n in(30000,61007,147123)); q=z.hit(df,a,False); g=c and q["n"]>=400 and q["edge99"][0]>0 and yrs(q); print(k,"PASS" if g else "no","causal",c,q)
    if g: ok.append(("pick",k,m.keep,{}))
print("gate passed:",[k for _,k,_,_ in ok])
if "open" in sys.argv:
    bad=set(sys.argv[sys.argv.index("open")+1:]); P=[]; H=[pd.read_pickle(S+f"/hold/{n}.pkl") for n in("qx","nf")]
    def boot(w,v): u,ix=np.unique(w,return_inverse=True); g=np.random.default_rng(7).integers(0,len(u),(20000,len(u))); b=np.bincount(ix,v)[g].sum(1)/np.bincount(ix)[g].sum(1); return float((b<=0).mean()),np.percentile(b,[2.5,97.5]).round(3).tolist()
    for t,k,r,O in ok:
        if k in bad: print(k,"not opened: failed the audit"); continue
        print("\n"+k); w=[];v=[]
        for x,n in zip(H,("Jun-Oct perp","Oct-Dec NQ")):
            if t=="rule": q=z.trades(x,r,**O); print(" ",n); z.report(x,q); w+=list(x.time.values[q.bar]//604800000); v+=list(q.pts/q.risk)
            else: a=np.asarray(r(x)).astype(bool); print(" ",n); z.hit(x,a); print("   all targets:",z.hit(x,np.ones(len(x)),False))
        if t=="pick":
            for x in H:
                for wk,y in x.assign(wk=x.time//604800000).groupby("wk"): pass
            q=[z.hit(x,np.asarray(r(x)).astype(bool),False) for x in H]; N=sum(a["n"] for a in q); e=sum(a["edge"]*a["n"] for a in q)/N; p=float(np.clip(max(a["p"] for a in q),0,1)); print("  pooled edge",round(e,3),"n",N,"(p = the worse of the two files)",p); P.append((p if e>0 else 1.,k))
        else: p,ci=boot(np.array(w),np.array(v)) if len(v)>4 else (1.,None); print("  pooled n",len(v),"avgR",round(float(np.mean(v)),3) if v else None,"95%",ci,"p",p); P.append((p,k))
    P.sort(); go=True
    for i,(p,k) in enumerate(P): go=go and p<=.05/(len(P)-i); print(k,"p",p,"LOCKED TEST PASSED" if go else "not proven")
