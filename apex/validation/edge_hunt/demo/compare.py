import json,sys,pandas as pd,numpy as np
W,E=sys.argv[1:3]
def load(n):
    d=json.load(open(f'{W}/{n}.json')); p=d['plots']; o={}
    for k,v in (p.items() if isinstance(p,dict) else ((x['title'],x) for x in p)):
        o[k]=np.array([np.nan if (x.get('value') if isinstance(x,dict) else x) is None else (x.get('value') if isinstance(x,dict) else x) for x in (v['data'] if isinstance(v,dict) and 'data' in v else v['values'] if isinstance(v,dict) else v)],float)
    c=pd.read_csv(f'{W}/{n}.csv'); f=pd.DataFrame(o); f['t']=pd.to_datetime(c.time,unit='ms',utc=True).dt.tz_convert('America/New_York').dt.tz_localize(None); f=pd.concat([f,c[['open','close']]],axis=1); return f
c=load('cal'); cal=pd.read_csv(E+'/split/open/us_market_calendar.csv',parse_dates=['date']).set_index('date')
c['d']=c.t.dt.normalize(); c=c.set_index('d'); j=c.join(cal,how='left'); e=((j.nyse_status=='open')).astype(int); bad=j[(j.full!=e)]; print('calendar days',len(j),'wrong',len(bad)); print(bad[['full','nyse_status']].to_string())
r=pd.read_pickle(E+'/review_lock/demo_ref.pkl')
for n,tf in (('a5',5),('b5',5),('c5',5),('d5',5),('d15',15),('d30',30),('d1',1)):
    f=load(n); f['d']=f.t.dt.normalize(); f['m']=f.t.dt.hour*60+f.t.dt.minute
    ok=f[f['Long above'].notna()]; s0=ok.d.min(); g=r[(r.d>=s0)&(r.d<=f.d.max())]
    exp=np.zeros(len(f)); ix={}
    for d,x in f.groupby('d').indices.items(): ix[d]=x
    miss=0
    for d,k,x,s in g[['d','k','x','s']].itertuples(index=False):
        i=ix.get(d); q=i[(f.m.to_numpy()[i]>=k-k%tf)&(f.m.to_numpy()[i]+tf<=x if x<960 else f.m.to_numpy()[i]+tf<960)]; exp[q]=s
    w=(f.d>=s0)&(f.m>=570)&(f.m+tf<960); df=f[w&(f.Position!=exp)]
    print(n,'from',s0.date(),'trades ref',len(g),'script',int(f['Demo trades'].iloc[-1]),'points ref',round(g.pts.sum(),1),'script',round(f['Demo points'].iloc[-1],1),'session bars',int(w.sum()),'different',len(df),sorted({str(z.date()) for z in df.d})[:12])
