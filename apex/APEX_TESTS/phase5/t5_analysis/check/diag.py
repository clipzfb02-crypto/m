import json,sys,os
sys.path.insert(0,'.')
import r67_eval as R
vd,s,j0,j1=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
ds=vd.rsplit('_',1)[1]
data={"ES34":"/home/user/m/apex/validation/data/ES_5m.csv.gz","ES":"/home/user/m/apex/validation/data/ES_5m.csv.gz","NQ":"/home/user/m/apex/validation/data/NQ_1h.csv.gz"}[ds]
FJ=json.load(open(f'runs/{vd}_s0.json'));LJ=json.load(open(f'runs/{vd}_s{s}.json'))
ohlc=R.load_ohlc(data);T=ohlc[0];tix={t:i for i,t in enumerate(T)}
fi0=tix[FJ['times'][0]]
F=R.Run(FJ,fi0,ohlc);L=R.Run(LJ,fi0+s,ohlc)
T0=L.t0
for j in range(j0,j1+1):
  print('j',j,'DOL F',F.P['DOL Price'][s+j],'L',L.P['DOL Price'][j],'aeF',round(F.ae[s+j],3),'aeL',round(L.ae[j],3), 'nsN',F.P['t5 nsN'][s+j],L.P['t5 nsN'][j])
  for nm,Rr,x in (('F',F,s+j),('L',L,j)):
    for tag in 'TNC':
      d=Rr.inp(tag,x)
      if d: print('  ',nm,tag,{k:d[k] for k in ('kind','src','price','st')},'formT<T0',d['formT']<T0,'wT0<T0',d['wT0']<T0,'confT>=T0',d['confT']>=T0, 'formIdx',tix.get(d['formT'],None)-(fi0+s) if d['formT'] in tix else None)
