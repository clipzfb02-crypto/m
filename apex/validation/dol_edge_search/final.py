"""Written before any helper result. final.py [open]: train gates for every rule file; with "open", ONE run on the locked data for those that pass.
Locked verdict: NQ 2025 avgR > 0 with a one-sided weekly-bootstrap p that survives Holm (5%) over the opened rules; NQ and ES 2026 are reported as support only."""
import sys,glob,importlib.util,os,numpy as np,pandas as pd
S=sys.argv[1]; sys.dont_write_bytecode=True; sys.path.insert(0,S+"/lab"); import z
df=z.load(); ok=[]
def boot(df,t):
    R=(t.pts/t.risk).values; w=df.time.values[t.bar]//604800000; u,ix=np.unique(w,return_inverse=True); g=np.random.default_rng(7).integers(0,len(u),(20000,len(u))); m=np.bincount(ix,R)[g].sum(1)/np.bincount(ix)[g].sum(1); return float((m<=0).mean())
for f in sorted(glob.glob(S+"/lab/rules/*.py")):
    sp=importlib.util.spec_from_file_location("r",f); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); k=os.path.basename(f)[:-3]
    try: z.causal(df,m.rule); c=True
    except Exception as e: c=False; print(k,"CAUSAL FAIL",repr(e)[:100])
    O={a:b for a,b in m.OPTS.items() if a=="flat"}; q=z.report(df,z.trades(df,m.rule,**O),False); fl=z.report(df,z.trades(df,m.rule,flip=True,**O),False)
    g=c and q["n"]>=150 and q["R95"][0]>0 and len(q["halfyears"])==4 and all(v[1]>0 for v in q["halfyears"].values()) and q["avgR"]>fl.get("avgR",0)
    print(k,"PASS" if g else "no",{x:q.get(x) for x in("n","win","avgR","R95","pts","med_risk","halfyears")},"flip",fl.get("avgR"))
    if g: ok.append((k,m.rule,O))
print("train gate passed:",[k for k,_,_ in ok])
if "open" in sys.argv:
    bad=set(sys.argv[sys.argv.index("open")+1:]); H=S+"/dist/z/hold/"; P=[]
    a=pd.concat([df.iloc[-6000:],pd.read_pickle(H+"nq2025.pkl")],ignore_index=True)
    for k,r,O in ok:
        if k in bad: print(k,"not opened: failed the audit"); continue
        t=z.trades(a,r,**O); t=t[t.bar>=6000]; print("\n"+k,"NQ 2025"); z.report(a,t); p=boot(a,t) if len(t)>4 else 1.; P.append((p,k)); print("  one-sided p",p)
        for nm,co,mr in(("nq2026",1.,4.),("es2026",.5,1.)): x=pd.read_pickle(H+nm+".pkl"); print(" ",nm); z.report(x,z.trades(x,r,cost=co,minrisk=mr,**O))
    P.sort(); go=True
    for i,(p,k) in enumerate(P): go=go and p<=.05/(len(P)-i); print(k,"p",p,"LOCKED TEST PASSED" if go else "not proven")
