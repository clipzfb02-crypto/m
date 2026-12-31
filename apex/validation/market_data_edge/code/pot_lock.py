"""PoT with Operating Mode LOCK (DEV-107). RULE FIXED BEFORE ANY OF THESE RESULTS (31 Dec 2026), except that the pooled 5m gap (-2.1 points) and part of the 1h result were known.
LOCK targets are often farther away, and every earlier PoT check used BALANCED targets. So in LOCK, PoT is shown for a group only if it passes the same rule on LOCK targets:
|said - seen| <= 0.03 overall and <= 0.08 in every tenth of the said value with >= 300 bars, for the group and for each of its markets. A group that was not run is not shown.
Groups: 5m Nasdaq 100 and S&P 500; 5m YM and RTY; 1m NQ and ES; Bitcoin 5m and 15m; 1h Nasdaq 100 and S&P 500. H = 60 bars, first 600 bars of each piece are warm-up.
usage: pot_lock.py WORK_FOLDER [steady]
steady (DEV-108): the same rule and pieces on STEADY targets (a rival needs 12 bars in a row). Fixed before any STEADY PoT number was read, except the pooled 5m gap printed by hold_len.py."""
import sys,json,glob,os,numpy as np,pandas as pd
sys.path.insert(0,__file__.rsplit("/",1)[0]); W=sys.argv[1]; ST=sys.argv[2:]==["steady"]; X="st_" if ST else ""; H5="st_h5" if ST else "h5_LOCK"; sys.argv=["x",W,"lv"]
import hold_len as L, pot_htf as P
def piece(f,csv,k0,kind):
    s,T,q,b=L.seg(f,csv); b=b.iloc[k0:k0+len(s)].reset_index(drop=True); s,T,q=s[:len(b)],T[:len(b)],q[:len(b)]; r=L.one(s,T,q,b,0); p=L.said(b,s,T,r["k"],5 if kind==1 else 0)
    if kind==2:   # flat: undo the volatility term of the 1h form
        from scipy.stats import norm
        tr=np.maximum(b.high,b.close.shift(1).fillna(b.close))-np.minimum(b.low,b.close.shift(1).fillna(b.close)); a=tr.ewm(alpha=1/14,adjust=False).mean().values; p=(2*norm.cdf(-np.clip(np.abs(T-b.close.values)/a,.25,6)/(.625*60**.5)))[r["k"]]
    return pd.DataFrame(dict(y=np.asarray(r["touch"],float),lv=p))
def grp(name,mk):
    R={m:pd.concat([piece(*x) for x in v]) for m,v in mk.items() if v}
    if len(R)<len(mk): print(name,"NOT RUN -> not shown"); return
    ok=[P.chk(m,r,"lv") for m,r in R.items()]+[P.chk("group",pd.concat(R.values()),"lv")]; print(name,"->","SHOW" if all(ok) else "HIDE")
if __name__=="__main__":
    h=lambda ls:[(f"{W}/out/{H5}_{x}_0.json",f"{W}/s5_{x}.csv",0,1) for x in ls]; z=lambda n,k:[(f,f"{W}/{n}.csv",int(f.rsplit("_",1)[1][:-5]),k) for f in sorted(glob.glob(f"{W}/out/{X}kl_{n}_*.json"))]
    grp("5m Nasdaq 100, S&P 500",{"Nasdaq":h("abcgh"),"S&P":h("def")})
    grp("5m YM, RTY",{n:z(n,1) for n in("YM_5m","RTY_5m")}); grp("1m NQ, ES",{n:z(n,2) for n in("NQ_1m","ES_1m")}); grp("Bitcoin 5m, 15m",{n:z(n,2) for n in("BTC_5m","BTC_15m")})
    grp("1h Nasdaq 100, S&P 500",{n:[(f,f"{W}/{n}_1h.csv",int(f.rsplit("_",1)[1][:-5]),3) for f in sorted(glob.glob(f"{W}/out/{X}k1_{n}_*.json"))] for n in("HNQ","HES")})
