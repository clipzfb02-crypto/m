# exam.py gate|confirm|last rule.py [...]   Same rules as README.md (fixed before any result). Run with LAB_DATA pointing at find, confirm or last.
import sys,os,importlib.util,numpy as np,pandas as pd,warnings; warnings.filterwarnings("ignore")
S="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/"; part=sys.argv[1]; os.environ["LAB_DATA"]=S+{"gate":"hunt/find","confirm":"hunt_keep/confirm","last":"hunt_keep/last"}[part]; sys.path.insert(0,S+"hunt"); import lab; from scipy.stats import t as tt
def load(f): sys.path.insert(0,os.path.dirname(os.path.abspath(f))); sp=importlib.util.spec_from_file_location("r"+str(abs(hash(f))),f); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def go(m,k,/,**p): b,s=m.signals(k,None,**p); return b,s,lab.run(b,s,**getattr(m,"KW",{}))
ps=[]
for f in sys.argv[2:]:
    m=load(f); nm=f.split("work/")[-1]; b,s,T=go(m,m.MKT); r=lab.score(T,nm,"exam",log=False); bad=[]
    for cst in (.5,2): q=lab.run(b,s,cost=lab.COST[m.MKT]*cst,**getattr(m,"KW",{})); print(f"   cost x{cst}: R {q.R.mean():.3f}",end="")
    print("   long/short aR",{int(k):(len(v),round(v.aR.mean(),3)) for k,v in T.groupby("d")},"years R",T.groupby(T.t.dt.year).R.mean().round(2).to_dict())
    if part=="gate":
        swing=T.hold.median()>1440; y,ny=map(int,r["yrs"].split("/")); pl=lab.placebo(b,s,**getattr(m,"KW",{})); la=lab.lookahead(lambda k,c:m.signals(k,c),m.MKT); nb=[go(m,m.MKT,**p)[2].aR.mean() for p in m.NEIGHBOURS]
        ok=dict(n=r["n"]>=(120 if swing else 250),R=r["R"]>0 and r["aR"]>0,t=r["t"]>=2.5,years=y>=5 and ny>=7,top5=r["top5"]<=.6,placebo=r["aR"]>pl.max(),look=la==0,neighbours=len(nb)>=4 and min(nb)>0)
        print("   placebo max %.3f  lookahead %d  neighbours %s"%(pl.max(),la,np.round(nb,3))); print("   GATE",("PASS" if all(ok.values()) else "FAIL "+str([k for k,v in ok.items() if not v])))
    elif part=="confirm": print("   EXAM 1","PASS" if r["R"]>0 and r["aR"]>0 and r["t"]>=1.65 else "FAIL")
    else: ps.append((nm,r["R"],float(tt.sf(r["t"],T.t.dt.floor("D").nunique()-1))))
    for k in ("SPX","DAX","XAU","BTC"):
        try: lab.score(go(m,k)[2],"   other market (information)","exam",log=False)
        except Exception as e: print("   ",k,"could not run:",str(e)[:80])
if ps:
    ps.sort(key=lambda x:x[2]); adj=0
    for i,(n,R,p) in enumerate(ps): adj=max(adj,min(1,p*(len(ps)-i))); print("EXAM 2",n,"R",R,"p",round(p,4),"Holm",round(adj,4),"PASS" if adj<.05 and R>0 else "FAIL")
