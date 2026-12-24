"""Line wrapping check for a Pine file: TradingView rejects a continuation line indented by a multiple of 4 spaces.

usage: python3 -I wrap_check.py FILE. "bad outside brackets" must be 0. Text only; reads no market data."""
import re,sys
L=open(sys.argv[1],encoding='utf-8').read().split('\n')
def strip(l):
    out='';q=None;i=0
    while i<len(l):
        c=l[i]
        if q:
            if c=='\\': i+=2; continue
            if c==q: q=None; out+='"'
        elif c in '"\'': q=c; out+='"'
        elif c=='/' and l[i:i+2]=='//': break
        else: out+=c
        i+=1
    return out.rstrip(), q
OP=re.compile(r'(\+|-|\*|/|%|\?|:|==|!=|<=|>=|<|>|\band|\bor|\bnot|,|(?<!=)=|:=)$')
LEAD=re.compile(r'\s*(\+|\*|/|%|\?|:|==|!=|<=|>=|<|>|and\b|or\b)')
depth=0;cont=0;bad=[];inp=[];uns=[];neg=0
prev=''
for n,l in enumerate(L,1):
    s,q=strip(l)
    if q: uns.append(n)
    if not s.strip(): continue
    ind=len(s)-len(s.lstrip(' '))
    if '\t' in l[:ind+1]: bad.append(('tab',n))
    isc = depth>0 or (bool(OP.search(prev)) and not prev.endswith("=>")) or bool(LEAD.match(s))
    if isc:
        cont+=1
        if ind%4==0: (inp if depth>0 else bad).append(('wrap',n,ind,l.strip()[:90]))
    d=sum(s.count(c) for c in '([')-sum(s.count(c) for c in ')]')
    depth+=d
    if depth<0: neg+=1; print('neg',n); depth=0
    prev=s
    if not isc and ind%4 and depth==0: bad.append(('indent',n,ind,l.strip()[:90]))
print('lines',len(L),'continuations',cont,'| open at end',depth,'| unterminated',uns[:5])
print('bad outside brackets',len(bad),bad[:15]); print('multiple of 4 inside brackets',len(inp),inp[:6])
print('max line length',max(map(len,L)))
