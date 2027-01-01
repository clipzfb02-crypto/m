import json,sys,re,pandas as pd,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
j,c,o=sys.argv[1:4]; W=int(sys.argv[4]) if len(sys.argv)>4 else 150; light=len(sys.argv)>5
D=json.load(open(j)); d=D["drawings"]; b=pd.read_csv(c); n=max(len(v if isinstance(v,list) else v["data"]) for v in D["plots"].values()); b=b[b.time.isin(D["times"])].reset_index(drop=True)
bg="#ffffff" if light else "#131722"
def col(s):
    if not s: return (0,0,0,0)
    m=re.match(r"rgba?\(([^)]+)\)",s)
    if m:
        v=[float(x) for x in m[1].split(",")]; return (v[0]/255,v[1]/255,v[2]/255,v[3] if len(v)>3 else 1)
    return s
fig,ax=plt.subplots(figsize=(7,9.5) if light else (14,7.5),facecolor=bg); ax.set_facecolor(bg); s=n-W
for i in range(s,n):
    r=b.iloc[i]; k=("#555555" if light else ("#26a69a" if r.close>=r.open else "#ef5350")); ax.plot([i,i],[r.low,r.high],color=k,lw=.8); ax.bar(i,abs(r.close-r.open) or .25,bottom=min(r.open,r.close),color="white" if light else k,edgecolor=k,linewidth=.9,width=.7)
v=b.iloc[s:]; lo,hi=v.low.min(),v.high.max(); 
A=lambda q:[x for x in d[q] if not x.get("_deleted")]
for x in A("boxes"):
    ax.add_patch(plt.Rectangle((x["left"],x["bottom"]),(n+60 if x.get("extend")=="right" else x["right"])-x["left"],x["top"]-x["bottom"],fc=col(x["bgcolor"]),ec="none"))
for l in A("lines"): 
    if l["x2"]>=s: ax.plot([max(s,l["x1"]),n+60 if l.get("extend")=="right" else l["x2"]],[l["y1"],l["y2"]],color=col(l["color"]),lw=l["width"]*1.3,ls="--" if "dash" in str(l["style"]) else ":" if "dot" in str(l["style"]) else "-")
for l in A("labels"):
    if l["y"] is None or l["x"]<s: continue
    st=l["style"]; tg=l["text"]; f=st.endswith("left") and "%" in tg and "·" not in tg
    va="top" if st.endswith("up") else "bottom" if st.endswith("down") else "center"
    ax.text(l["x"]+(1 if "left" in st else 0),l["y"],tg,color=col(l["textcolor"]),fontsize=12 if f else 8 if "●"!=tg else 10,ha="left" if "left" in st else "center",va=va,clip_on=True,bbox=dict(fc=col(l["color"]),ec="none",pad=3) if f else None)
    if hi+150>l["y"]>lo-150: print(repr(tg),l["x"],l["y"])
m=(hi-lo)*(.3 if light else .35);  ax.set_ylim(lo-m,hi+m); ax.set_xlim(s,n+(45 if light else 60)); ax.yaxis.tick_right(); ax.tick_params(colors="#888"); plt.tight_layout(); plt.savefig(o,dpi=90)
print(json.dumps(d["tables"])[:1800])
