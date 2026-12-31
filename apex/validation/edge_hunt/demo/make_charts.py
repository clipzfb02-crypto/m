import pandas as pd,sys
D,W=sys.argv[1:3]
a=pd.read_parquet(D+'/NAS100.parquet')
if 'time_utc' not in a: print(a.columns)
a=a[a.time_local>='2017-12-01'].copy()
u=a.time_local.dt.tz_localize('America/New_York',ambiguous='NaT',nonexistent='NaT').dt.tz_convert('UTC'); a['t']=u; a=a.dropna(subset=['t']); a['time']=a.t.dt.floor('min').astype('int64')
print(a.t.dtype)
def seg(n,s,e,m):
    b=a[(a.time_local>=s)&(a.time_local<e)]; g=b.set_index('t').resample(f'{m}min').agg(open=('open','first'),high=('high','max'),low=('low','min'),close=('close','last')).dropna()
    g['volume']=1; g.insert(0,'time',g.index.as_unit('ms').astype('int64')); g.to_csv(f'{W}/{n}.csv',index=False); print(n,len(g))
seg('a5','2018-01-02','2018-10-01',5); seg('b5','2024-12-01','2025-07-01',5); seg('c5','2025-06-10','2026-01-10',5); seg('d5','2025-12-20','2026-11-14',5)
seg('d1','2026-09-01','2026-10-20',1); seg('d15','2026-07-01','2026-11-14',15); seg('d30','2026-07-01','2026-11-14',30)
