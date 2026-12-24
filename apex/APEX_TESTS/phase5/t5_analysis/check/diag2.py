import json, sys
sys.path.insert(0, '.')
import r67_eval as R
vd, s, js = sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3].split(',')]
data = "/home/user/m/apex/validation/data/NQ_1h.csv.gz" if vd.endswith('NQ') else "/home/user/m/apex/validation/data/ES_5m.csv.gz"
FJ = json.load(open(f'runs/{vd}_s0.json')); LJ = json.load(open(f'runs/{vd}_s{s}.json'))
ohlc = R.load_ohlc(data); T = ohlc[0]; tix = {t: i for i, t in enumerate(T)}
fi0 = tix[FJ['times'][0]]
F = R.Run(FJ, fi0, ohlc); L = R.Run(LJ, fi0 + s, ohlc); T0 = L.t0
for j in js:
    print('j', j, 'DOL F', F.P['DOL Price'][s+j], 'L', L.P['DOL Price'][j])
    nsF, nsL = F.nearset(s+j), L.nearset(j)
    for nm, Rr, x, other in (('F', F, s+j, nsL), ('L', L, j, nsF)):
        for tag in 'TNC':
            d = Rr.inp(tag, x)
            if d:
                print('  ', nm, tag, 'hid', int(d['hid']), 'src', d['src'], 'kind', d['kind'], 'px', d['price'], 'st', d['st'], 'formT<T0', d['formT'] < T0, 'wT0<T0', d['wT0'] < T0,
                      'inOtherNS', (d['hsp'] in other) if other is not None else 'ovf')
    # does the later run hold an object with F target's price?
    dT = F.inp('T', s+j)
    if dT:
        for i in range(int(L.P['t5 nsN'][j] or 0)):
            pass
