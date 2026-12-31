"""Three trades per rule by hand, straight from the files. Bars, signals and arithmetic, no profit figures."""
import sys, numpy as np, pandas as pd
from common_b import el
import importlib
END="2022-12-31"
D=lambda k:el.load(k,end=END).set_index("date")
def tr(t): return importlib.import_module(t).run(end=END)
def pick(t,n=3): return t.iloc[[len(t)//9,len(t)//2,len(t)-2]]
def show(t): return f"{t.entry_time} -> {t.exit_time} dir {t.direction} px {t.entry_px:.4f} -> {t.exit_px:.4f}"
spy,qqq,ief=D("etf_SPY"),D("etf_QQQ"),D("etf_IEF")
def pct(d,i): return d.adj_close.iloc[i]/d.adj_close.iloc[i-1]-1
for t,d in (("t11",spy),("t12",qqq)):
    print("==",t)
    for _,x in pick(tr(t).trades).iterrows():
        i=d.index.get_loc(x.entry_time.normalize()); j=d.index.get_loc(x.exit_time.normalize()); c=d.adj_close
        ch=c.diff().iloc[1:i+1]; w=0.5**np.arange(40); u=(ch.clip(lower=0).iloc[-40:][::-1].to_numpy()*w).sum()/2; dn=((-ch).clip(lower=0).iloc[-40:][::-1].to_numpy()*w).sum()/2
        print(show(x)); print("  closes",c.iloc[i-3:i+1].round(3).tolist(),"up avg %.4f down avg %.4f RSI2 = %.2f < 10; SMA200 %.3f < close; file px %.4f"%(u,dn,100*u/(u+dn),c.iloc[i-199:i+1].mean(),c.iloc[i]))
        print("  day before: RSI signal needs flat; later closes vs SMA5:",[(str(d.index[k].date()),round(c.iloc[k],3),round(c.iloc[k-4:k+1].mean(),3)) for k in range(i+1,j+1)])
for t,d in (("t13",qqq),("t14",spy)):
    print("==",t)
    for _,x in pick(tr(t).trades).iterrows():
        i=d.index.get_loc(x.entry_time.normalize()); j=d.index.get_loc(x.exit_time.normalize()); print(show(x))
        for k in range(i-1,j+1):
            r=d.iloc[k]; print("  ",d.index[k].date(),"H %.4f L %.4f C %.4f IBS %.4f"%(r.adj_high,r.adj_low,r.adj_close,(r.adj_close-r.adj_low)/(r.adj_high-r.adj_low)))
print("== t17")
for _,x in pick(tr("t17").trades).iterrows():
    i=spy.index.get_loc(x.entry_time.normalize()); print(show(x)); print("  ",[(str(spy.index[k].date()),spy.index[k].day_name(),round(spy.adj_close.iloc[k],4)) for k in (i-1,i,i+1)])
x=pd.bdate_range("1994-01-01",END); dd=spy.adj_close; mon=dd.index[(dd.index.dayofweek==0)&(dd<dd.shift())]; print("  falling Mondays without trade:",[str(a.date()) for a in mon.difference(tr("t17").trades.entry_time.dt.normalize())])
print("== t08")
def lead(day):
    p=day.to_period("M"); base=spy.index[spy.index<p.start_time][-1]
    a,b=spy.adj_close[day]/spy.adj_close[base],ief.adj_close[day]/ief.adj_close[base]
    return f"{day.date()} base {base.date()} SPY {spy.adj_close[base]:.3f}->{spy.adj_close[day]:.3f} = {a:.4f}, IEF {ief.adj_close[base]:.3f}->{ief.adj_close[day]:.3f} = {b:.4f} -> {'short' if a>b else 'long'}"
for _,x in pick(tr("t08").trades).iterrows():
    m=x.entry_time.to_period("M"); days=spy.index[(spy.index>=m.start_time)&(spy.index<=m.end_time)][-5:]; print(show(x)); [print("  ",lead(q)) for q in days]; print("   first day after",spy.index[spy.index>m.end_time][0].date())
print("== t09")
for _,x in pick(tr("t09").trades).iterrows():
    m=x.entry_time.to_period("M"); days=spy.index[(spy.index>=m.start_time)&(spy.index<=m.end_time)]; q=x.entry_time.normalize(); k=days.get_loc(q)
    print(show(x)); print("   day is",len(days)-k,"from month end; previous close:",lead(days[k-1]),"| file open/close %.4f %.4f"%(spy.adj_open[q],spy.adj_close[q]))
t9=tr("t09").trades; c=el.calendar(); e=c.index[c.early]; e=e[(e>="2002-08")&(e<="2022-12-31")]; print("   early closes traded:",int(t9.entry_time.dt.normalize().isin(e).sum()))
print("== t10")
zn=D("fut_ZN"); t=tr("t10").trades; print(t.iloc[0][["entry_time","exit_time"]].tolist())
for i in (100,363,364,480):
    x=t.iloc[i]; m=x.entry_time.to_period("M"); d,cn=(zn,"close_ratio_adj") if x.entry_time.year<2013 else (ief,"adj_close"); q=d[(d.index>=m.start_time)&(d.index<=m.end_time)][cn].iloc[-5:]; print(show(x)); print("  ",[(str(a.date()),round(b,4)) for a,b in q.items()])
print("== t07")
r=tr("t07"); ex=r.extras; W=r.weights.stock; idx=ief.index
B=pd.Series(ex["B"],idx);A=pd.Series(ex["A"],idx);K=pd.Series(ex["cal"],idx)
bill=pd.Series(0.0,idx)
f=el.etf_returns("etf_SPY",END).cc_x.reindex(idx); g=el.etf_returns("etf_IEF",END).cc_x
for day in ("2003-06-30","2012-10-26","2020-03-31"):
    i=idx.get_loc(pd.Timestamp(day)); m=idx[i].to_period("M"); st=idx[idx<m.start_time][-1]; seg=idx[(idx>st)&(idx<=idx[i])]
    gs,gb=(1+f[seg]).prod(),(1+g[seg]).prod(); w=.6*gs/(.6*gs+.4*gb)
    # threshold portfolios: replay from scratch by the plain definition
    S=[]
    for d in range(26):
        w0=.6
        for k in range(1,i+1):
            dr=w0*(1+f.iloc[k])/(w0*(1+f.iloc[k])+(1-w0)*(1+g.iloc[k])); s=dr-.6
            w0=.6 if abs(w0-.6)>=d/1000 else dr
        S.append(s)
    print(day,"calendar weight since",st.date(),"%.5f"%w,"module %.5f"%(K.iloc[i]+.6),"| A by hand %.5f module %.5f"%(-np.mean(S)/.015,A.iloc[i]))
    j=idx.get_indexer([idx[(idx>=m.start_time)&(idx<=m.end_time)][-5]])[0]; n=len(idx[(idx>=m.start_time)&(idx<=m.end_time)])
    for k in range(j-1,j+7): print("     ",idx[k].date(),"Cal %+.5f B %+d A %+.4f W %+.4f"%(K.iloc[k],B.iloc[k],A.iloc[k],W.iloc[k-60]))
