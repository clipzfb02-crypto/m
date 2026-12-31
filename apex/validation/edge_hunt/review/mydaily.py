"""Own version of tests 7 to 14 and 17 from the raw open files. No import of lib or rules."""
import os,sys,json
import numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); D=os.environ.get("EDGE_DATA",os.path.join(os.path.dirname(H),"split/open"))
OUT=os.environ.get("MINE_OUT",H)
RT={"ES":(1.2,2.4),"NQ":(1.0,2.0),"ZN":(2.0,4.0)}
cal=pd.read_csv(D+"/us_market_calendar.csv",parse_dates=["date"]).set_index("date")
def etf(k): return pd.read_parquet(f"{D}/etf_{k}.parquet",columns=["date","adj_open","adj_high","adj_low","adj_close"]).set_index("date")
_b=pd.read_parquet(D+"/BILL.parquet").dropna().set_index("date")["dtb3_bond_equiv_pct"]/100
_pub=_b.copy(); _pub.index=_pub.index+pd.offsets.BDay(1)              # known one business day later
def bill(dates): return _pub.reindex(_pub.index.union(dates)).ffill().reindex(dates).to_numpy()
def frame(k):
    d=etf(k); c=d.adj_close; nd=pd.Series(d.index).diff().dt.days.to_numpy(float); r=pd.Series(bill(d.index),d.index).shift().to_numpy()
    d["nights"]=np.nan_to_num(nd); d["bill"]=r*nd/365; d["x"]=c/c.shift()-1-d.bill; d["co"]=d.adj_open/c.shift()-1-d.bill; d["oc"]=c/d.adj_open-1
    return d
def costs(pos,nights,m,stress=0,carry=True):
    """pos[i] held into row i. Buy half booked on the first row held, sell half on the last row held."""
    rt=RT[m][stress]/1e4; n=len(pos); out=np.zeros(n)
    for i in range(n):
        p=pos[i]; q=pos[i-1] if i else 0.0
        if p==q: continue
        if p*q<0: up,dn=abs(p),abs(q)
        else: up,dn=max(abs(p)-abs(q),0),max(abs(q)-abs(p),0)
        out[i]+=up*rt/2
        if dn: out[i-1]+=dn*rt/2
    if carry: out+=(np.where(pos>0,pos*0.003,0)+np.abs(pos)*4*rt)*nights/365
    return out
def rows(idx,y,X,extra=None):
    d=pd.DataFrame({"y":y},index=idx)
    for i,x in enumerate(X): d[f"x{i}"]=x
    for k,v in (extra or {}).items(): d[k]=v
    return d
def finish(idx,sig,d,m,first=1):
    """sig[i] decided at close i"""
    pos=np.r_[0.0,sig[:-1]]; x=np.nan_to_num(d.x.to_numpy())
    # a position that is dropped at the very last close pays its exit there
    c=costs(np.r_[pos,sig[-1]],np.r_[d.nights.to_numpy(),0],m)[:-1]; cs=costs(np.r_[pos,sig[-1]],np.r_[d.nights.to_numpy(),0],m,1)[:-1]
    f=rows(idx,pos*x-c,[x],{"pos":pos,"ys":pos*x-cs})
    # next open: old position overnight, new one in the day, 0.5 bp a unit more, carry on the old position
    old=np.r_[0.0,pos[:-1]]; gross=np.zeros(len(pos)); co,oc=np.nan_to_num(d.co.to_numpy()),d.oc.to_numpy()
    same=old==pos
    gross=np.where(same,pos*x,old*co+pos*oc)
    rt=RT[m][0]/1e4; tr=np.abs(pos-old); f["yo"]=gross-tr*(rt/2+0.5e-4)-(np.where(old>0,old*0.003,0)+abs(old)*4*rt)*d.nights.to_numpy()/365
    return f.iloc[first:]
def rsi(c,n=2):
    ch=np.diff(c,prepend=np.nan); u=np.where(ch>0,ch,0.0); v=np.where(ch<0,-ch,0.0); out=np.full(len(c),np.nan)
    U,V=u[1:n+1].mean(),v[1:n+1].mean(); out[n]=100*U/(U+V)
    for i in range(n+1,len(c)): U=(U*(n-1)+u[i])/n; V=(V*(n-1)+v[i])/n; out[i]=100-100/(1+U/V) if V>0 else 100.
    return out
def t_rsi(k,m):
    d=frame(k); c=d.adj_close.to_numpy(); s200=d.adj_close.rolling(200).mean().to_numpy(); s5=d.adj_close.rolling(5).mean().to_numpy(); r=rsi(c)
    sig=np.zeros(len(c)); on=False
    for i in range(250,len(c)):
        if on: on = not c[i]>s5[i]
        else: on = c[i]>s200[i] and r[i]<10
        sig[i]=on
    return finish(d.index,sig,d,m,250)
def t_ibs(k,m):
    d=frame(k); raw=pd.read_parquet(f"{D}/etf_{k}.parquet",columns=["high","low","close"]); h,l,c=(raw[x].to_numpy() for x in("high","low","close"))
    with np.errstate(all="ignore"): v=(c-l)/(h-l)
    sig=((h>l)&(np.round(v,5)<=0.2)).astype(float)
    return finish(d.index,sig,d,m,1)
def t_tt():
    d=frame("SPY"); i=d.index; c=d.adj_close.to_numpy()
    full=set(cal.index[(cal.nyse_status=="open")&(cal.nyse_open_et=="09:30")&(cal.nyse_close_et=="16:00")]); opn=set(cal.index[cal.nyse_status!="closed"])
    sig=np.zeros(len(c)); days=set(i)
    short90={"1994-02-11","1996-01-08","1997-10-27"}              # 90s Mondays that were not full: 1996-01-08 (storm), 1997-10-27 (halt)
    for t in range(1,len(c)):
        a=i[t]
        if a.dayofweek!=0: continue
        nx=a+pd.Timedelta(days=1)
        if a.year>=2000: ok=a in full and (nx in opn)
        else: ok=str(a.date()) not in short90 and (nx in days)
        sig[t]=ok and c[t]<c[t-1]
    return finish(i,sig,d,"ES",1)
def month_tables(idx):
    """rank from the month end using the NYSE calendar (all months here are after 2000)"""
    td=cal.index[cal.nyse_status!="closed"]; s=pd.Series(range(len(td)),td); g=s.groupby([td.year,td.month]); end=g.transform("max")-s+1; beg=s-g.transform("min")+1
    return end.reindex(idx).to_numpy(),beg.reindex(idx).to_numpy()
def lead():
    a,b=etf("SPY").adj_close,etf("IEF").adj_close; a=a.reindex(b.index); per=b.index.to_period("M")
    pa=a.groupby(per).last().shift().reindex(per).to_numpy(); pb=b.groupby(per).last().shift().reindex(per).to_numpy()
    return b.index,np.nan_to_num(np.sign(a.to_numpy()/pa-b.to_numpy()/pb))
def t08():
    i,s=lead(); fe,_=month_tables(i); d=frame("SPY").reindex(i); f=finish(i,np.where(fe<=5,-s,0.)+0.,d,"ES",0); return f[f.index>="2002-08-01"]
def t09():
    i,s=lead(); fe,_=month_tables(i); d=frame("SPY").reindex(i); early=(cal.nyse_status=="early_close").reindex(i).to_numpy()
    pos=np.where((fe<=4)&~early,-np.r_[0,s[:-1]],0.)+0.; x=d.oc.to_numpy(); f=rows(i,pos*x-abs(pos)*1.7e-4,[x],{"pos":pos,"ys":pos*x-abs(pos)*2.9e-4}); return f[f.index>="2002-08-01"]
def t10():
    z=pd.read_parquet(D+"/fut_ZN.parquet",columns=["date","close_ratio_adj"]).set_index("date").close_ratio_adj; r=z/z.shift()-1; r=r[r.index<"2013"]
    td=r.index; s=pd.Series(range(len(td)),td); fe1=(s.groupby([td.year,td.month]).transform("max")-s+1).to_numpy()
    b=frame("IEF"); b=b[b.index>="2013"]; fe2,_=month_tables(b.index)
    idx=td.append(b.index); x=np.nan_to_num(np.r_[r.to_numpy(),b.x.to_numpy()]); fe=np.r_[fe1,fe2]
    sig=np.zeros(len(x)); 
    for t in np.flatnonzero(fe==4): sig[t:t+3]=1
    pos=np.r_[0.,sig[:-1]]; q=np.r_[pos,sig[-1]]; z0=np.zeros(len(q))
    return rows(idx,pos*x-costs(q,z0,"ZN",0,False)[:-1],[x],{"pos":pos,"ys":pos*x-costs(q,z0,"ZN",1,False)[:-1]}).iloc[1:]
def t07():
    s,b=frame("SPY"),frame("IEF"); s=s.reindex(b.index); rs,rb=s.x.to_numpy(),b.x.to_numpy(); n=len(rs); fe,fs=month_tables(b.index)
    A=np.zeros(n); B=np.zeros(n); w=np.full(26,.6); wc=.6; calv=np.zeros(n); k5=0.
    lim=np.arange(26)/1000.
    for t in range(1,n):
        dr=w*(1+rs[t])/(w*(1+rs[t])+(1-w)*(1+rb[t])); A[t]=-(dr-.6).mean()/.015; w=np.where(np.abs(w-.6)>=lim,.6,dr)
        wc=wc*(1+rs[t])/(wc*(1+rs[t])+(1-wc)*(1+rb[t])); calv[t]=wc-.6
        if fe[t]==5: k5=np.sign(calv[t])
        if fe[t]<=5: B[t]=-np.sign(calv[t])
        elif fs[t]==1: B[t]=k5
        if fe[t]==1: wc=.6
    W=(A+B)/2; W[:60]=0
    pos=np.r_[0.,W[:-1]]; ng=np.nan_to_num(b.nights.to_numpy()); ng[0]=0; q=np.r_[pos,W[-1]]; q0=np.r_[ng,0]
    xs,xb=np.nan_to_num(rs),np.nan_to_num(rb); xs[0]=0
    c=[(costs(q,q0,"ES",z)+costs(-q,q0,"ZN",z,False))[:-1] for z in(0,1)]
    f=rows(b.index,pos*(xs-xb)-c[0],[xs,xb],{"pos":pos,"ys":pos*(xs-xb)-c[1]})
    old=np.r_[0.,pos[:-1]]; keep=np.where(old*pos>0,np.sign(pos)*np.minimum(abs(old),abs(pos)),0)
    leg=lambda sg,d,x:sg*(keep*x+(old-keep)*np.nan_to_num(d.co.to_numpy())+(pos-keep)*d.oc.to_numpy())
    tr=abs(pos-old); f["yo"]=leg(1,s,xs)+leg(-1,b,xb)-tr*(0.6e-4+0.5e-4)-tr*(1e-4+.5e-4)-(np.where(old>0,old*.003,0)+abs(old)*4*1.2e-4)*ng/365
    return f.iloc[60:]
ALL={"t07":t07,"t08":t08,"t09":t09,"t10":t10,"t11":lambda:t_rsi("SPY","ES"),"t12":lambda:t_rsi("QQQ","NQ"),"t13":lambda:t_ibs("QQQ","NQ"),"t14":lambda:t_ibs("SPY","ES"),"t17":t_tt}
if __name__=="__main__":
    for t in sys.argv[1:] or ALL: ALL[t]().to_parquet(f"{OUT}/mine_{t}.parquet"); print(t,"built",flush=True)
