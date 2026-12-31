import os,sys,numpy as np,pandas as pd
from mystats import test_A
H=os.path.dirname(os.path.abspath(__file__)); ref=pd.read_csv(H+"/../results/open.csv").set_index("id")
i=(("2010-11-15","2016-12-31"),("2017-01-01","2022-12-31")); r=(("2002-07-30","2009-12-31"),("2010-01-01","2022-12-31"))
PER={**{t:i for t in("t01","t02","t04","t15")},**{t:r for t in("t07","t08","t09")},"t10":(("1990-01-01","2018-12-31"),[("1982-09-01","1989-12-31"),("2019-01-01","2022-12-31")]),
 "t11":(("1993-01-01","2007-12-31"),("2008-01-01","2022-12-31")),"t13":(("1993-01-01","2013-05-10"),("2013-05-13","2022-12-31")),"t17":(("1994-01-01","2009-12-31"),("2010-01-01","2022-12-31")),
 "t18":(("1990-01-01","2009-12-31"),("2010-01-01","2022-12-31")),"t20":(("2015-01-01","2018-12-31"),("2019-01-01","2022-12-31"))}
PER["t12"]=PER["t11"];PER["t14"]=PER["t13"];PER["t19"]=PER["t18"]
def mask(d,p):
    m=np.zeros(len(d),bool)
    for a,b in ([p] if isinstance(p,tuple) else p): m|=(d>=a)&(d<=b)
    return m
if __name__=="__main__":
  for t in sys.argv[1:]:
    f=pd.read_parquet(f"{H}/mine_{t}.parquet"); l=pd.read_parquet(f"{H}/libdump/{t}_daily.parquet"); R=ref.loc[t]
    both=f.index.intersection(l.index); X=[c for c in f if c[0]=="x" and c[1:].isdigit()]
    diff=(f.y.reindex(both)-l.net.reindex(both)).abs(); xl=[c for c in l if c.startswith("x_")]
    xd=max((f[a].reindex(both)-l[b].reindex(both)).abs().max() for a,b in zip(X,xl))
    D,C=PER[t]; o=mask(f.index,D)|mask(f.index,C); g=f[o]; big=t in("t18","t19","t20"); ppy=365 if t=="t20" else 252
    s=test_A(g.y,g[X],g.index,21 if big else 10,"month" if t in("t08","t09","t10") else 21 if big else 10,ppy=ppy)
    sd=[test_A(f.y[m],f[X][m],f.index[m],10,10,B=10,ppy=ppy) for m in(mask(f.index,D),mask(f.index,C))]
    means=[f.y[mask(f.index,q)].mean()*ppy for q in(D,C)]
    print(f"{t} days mine {len(f)} lib {len(l)} only-one {len(f)+len(l)-2*len(both)}; days net differs>1e-7: {(diff>1e-7).sum()} max {diff.max()*1e4:.4f}bp on {diff.idxmax().date()}; benchmark max diff {xd*1e4:.4f}bp")
    print(f"   alpha/y mine {100*s['alpha_y']:.3f}% lib {100*R.open_alpha_annual:.3f}% | t {s['t']:.3f} / {R.open_t:.3f} | p_nw {s['p_nw']:.6f} / {R.open_p_nw:.6f} | p_boot {s['p_boot']:.5f} / {R.open_p_boot:.5f} | p {s['p']:.5f} / {R.raw_p:.5f}")
    print(f"   net/y {100*g.y.mean()*ppy:.3f}% / {100*R.open_annual_return:.3f}% | D,C net {100*means[0]:.2f},{100*means[1]:.2f} / {100*R.D_annual_return:.2f},{100*R.C_annual_return:.2f} | D,C alpha {100*sd[0]['alpha_y']:.2f},{100*sd[1]['alpha_y']:.2f} / {100*R.D_alpha_annual:.2f},{100*R.C_alpha_annual:.2f} | stress {100*g.ys.mean()*ppy:.3f} / {100*R.open_stress_annual_return:.3f}")
    if "yo" in f:
        a=test_A(g.yo,g[X],g.index,B=10)["alpha_y"]; print(f"   next open alpha {100*a:.3f} / {100*R.variant_alpha_annual_next_open:.3f}")
