import pandas as pd,numpy as np
S="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/"
L=lambda r:pd.concat([pd.read_csv(f"trades/{r}_NAS_{p}.csv",parse_dates=["t"]) for p in("find","confirm","last")])
A,B=L("stretch"),L("boxidea"); W,H=1080,1350; x0,x1,y0,y1=84,1044,420,1090; a,b=pd.Timestamp("2011-01-01"),pd.Timestamp("2026-12-31"); lo,hi=-150,400
X=lambda t:x0+(x1-x0)*((pd.Timestamp(t)-a)/(b-a)); Y=lambda v:y1-(y1-y0)*(v-lo)/(hi-lo)
def path(T): d=T.groupby(T.t.dt.date).R.sum().cumsum(); return f"M{x0} {Y(0):.1f}"+"".join(f"L{X(k):.1f} {Y(v):.1f}" for k,v in d.items()),d.iloc[-1]
pa,ea=path(A); pb,eb=path(B); o=[]; T=lambda x,y,s,z=24,c="#9c9c9c",w=400,an="start":o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{z}" fill="{c}" font-weight="{w}" text-anchor="{an}">{s}</text>')
P,M="#efefef","#a8a8a8"
T(36,76,"NQ backtest, 2011 to 2026",46,P,700); T(36,124,"About 900 tries. 14 good candidates. 0 passed the final test.",27,M)
# keys
def key(y,c,h,s): o.append(f'<line x1="36" x2="72" y1="{y-8}" y2="{y-8}" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'); T(86,y,h,26,P,600); T(86,y+33,s,22,M)
key(184,"#338ced","Closest rule: go with the move on a big day",f"2,016 trades, {100*(A.R>0).mean():.0f}% wins, {A.R.mean():+.2f}R per trade. Failed the final test."); key(262,"#e76624","Your box idea: under the box, back above, run to target",f"4,841 trades, {100*(B.R>0).mean():.0f}% wins, {B.R.mean():+.3f}R per trade. Loses slowly.".replace("-","−"))
per=[("2011-01-01","2018-01-01","SEARCH","2011 to 2017"),("2018-01-01","2023-01-01","TEST 1","2018 to 2022"),("2023-01-01","2026-12-31","FINAL TEST","2023 to 2026")]
for k,(s,e,n,z) in enumerate(per):
    if k==2: o.append(f'<rect x="{X(s):.1f}" y="{y0-84}" width="{X(e)-X(s):.1f}" height="{y1-y0+84}" fill="#242424"/>')
    m=(X(s)+X(e))/2; T(m,y0-52,n,22,P,700,"middle"); T(m,y0-24,z,21,M,400,"middle")
    if k: o.append(f'<line x1="{X(s):.1f}" x2="{X(s):.1f}" y1="{y0-84}" y2="{y1}" stroke="#4a4a4a" stroke-width="1.5"/>')
for v in range(-100,401,100): o.append(f'<line x1="{x0}" x2="{x1}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{"#777" if v==0 else "#303030"}" stroke-width="{1.5 if v==0 else 1}"/>'); T(x0-10,Y(v)+7,(f"+{v}R" if v>0 else f"{v}R".replace("-","−") if v else "0"),20,M,400,"end")
for y in range(2011,2027,3): T(X(f"{y}-01-01"),y1+32,y,20,M,400,"start" if y==2011 else "middle")
for p,c in((pb,"#e76624"),(pa,"#338ced")): o.append(f'<path d="{p}" fill="none" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>')
T(x1-4,Y(ea)-22,f"+{ea:.0f}R",28,P,700,"end"); T(x1-4,Y(eb)-24,f"−{-eb:.0f}R",28,P,700,"end")
for k,(s,e,n,z) in enumerate(per):
    G=A[(A.t>=s)&(A.t<=pd.Timestamp(e)+pd.Timedelta("1D"))]; print(n,len(G),G.R.mean(),G.R.sum())
h=1178; T(36,h,"Blue line, average per trade",24,P,600)
for k,(s,e,n,z) in enumerate(per):
    G=A[(A.t>=s)&(A.t<e)]; x=400+k*215; T(x,h,f"{G.R.mean():+.2f}R",30,P,700); T(x,h+30,n.capitalize() if k else "Search years",20,M)
T(36,1256,"1R = what you risk on one trade. Costs are included. Tested on a Nasdaq 100 price feed.",21,M)
T(36,1287,"Search years look good because the rules were picked there. In the final test the blue line",21,M); T(36,1315,"made less than half of test 1 per trade, with a 29R fall on the way. Could still be luck.",21,M)
open("pic.html","w").write(f'<body style="margin:0;background:#191919"><svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Inter">{"".join(o)}</svg>')
