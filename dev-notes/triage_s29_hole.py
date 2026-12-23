"""Triage of one Phase 6 row (S29_overnight_CL_real, C5_bounds; settings with H = 60): the count of tools/explain_c4c5.py with the one
rule of ARCH 9.2 that the tool leaves out: a move with a HOLE (missing candles) inside is not counted.
Usage: python -I triage_s29_hole.py S CME   (S/s29/res = results folder of a run_stress.mjs run of S29 with tag apex_v_fast)
Result 2026-12-23: ring counts equal the script's on all bars, 61 of 61 flagged values are the Hazen quantile, 0 without the cause."""
import sys,json,datetime as d
sys.path.insert(0,"/home/user/m/apex/APEX_TESTS/phase6/tools"); sys.path.insert(0,"/home/user/m/apex/APEX_TESTS/phase6/ref")
import explain_c4c5 as X, sutr_foundation as F, numpy as np
C=X.C;S=sys.argv[1];h=60
c=json.load(open(X.STRESS+"/out/S29_overnight_CL_real.json"));r=json.load(open(S+"/s29/res/apex_v_fast/S29_overnight_CL_real.json"))
k=[k for k in c[0] if "ime" in k];print(k)
t=np.array([x["openTime"] for x in c],dtype=np.int64);u=lambda x:str(d.datetime.fromtimestamp(x/1000,d.timezone.utc))
P=r["full"]["plots"];tick=C.num(r.get("mintick")) or .01
import inspect
hole=F.hole_flags(t,t+3600000,sys.argv[2])
H=[i for i in range(len(c)) if hole[i]];print("holes",[(i,u(t[i-1]),u(t[i])) for i in H])
a=C.atr14_series(c,tick);A=X.pick(P,X.ATR);ends=(P[X.LO],P[X.HI])
psi=[C.num(A[i])/x["close"] if C.num(A[i]) else None for i,x in enumerate(c)]
third=[]
for i,x in enumerate(psi):
    w=psi[i-500:i] if i>=500 else [];third.append(None if x is None or not w or None in w else min(2,int(sum(1 for y in w if y<=x)/5/33.33+1e-12)))
rings=([],[],[]);n=bad=cnt=0;eq=0;least=1
for i,x in enumerate(c):
    if i>=h and third[i-h] is not None and not hole[i-h+1:i+1].any():
        q=rings[third[i-h]];q.append((x["close"]-c[i-h]["close"])/C.num(A[i-h]));del q[:-33*h]
    cnt+=[len(z) for z in rings]!=[P["t5 m20 nH%d"%j][i] for j in range(3)]
    s=C.num(A[i]);w=c[max(0,i-499):i+1];b0,b1=min(y["low"] for y in w)-10*a[i],max(y["high"] for y in w)+10*a[i]
    for j,e in enumerate(ends):
        y=C.num(e[i])
        if y is None or b0<=y<=b1: continue
        n+=1;z=(y-x["close"])/s;q=rings[third[i]] if len(rings[third[i]])>=600 else [g for R in rings for g in R]
        m=sum(1 for g in q if (g<=z+1e-6 if j==0 else g>=z-1e-6));least=min(least,m/len(q));bad+=m<.1*len(q)-.5
        eq+=abs(np.percentile(q,10 if j==0 else 90,method="hazen")-z)<1e-6
print("bars where the ring counts differ from the script:",cnt,"| flagged values",n,"without the cause",bad,"least %.3f"%least,"equal to the Hazen quantile:",eq)
