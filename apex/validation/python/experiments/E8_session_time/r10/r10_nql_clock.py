import pandas as pd, numpy as np
SP="/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad"
f=SP+"/i2/dl/data_src/data/Dataset_NQ_1min_2022_2025.csv"
d=pd.read_csv(f)
print(d.columns.tolist(), len(d))
print(d.head(3).to_string()); print(d.tail(3).to_string())
t=pd.to_datetime(d.iloc[:,0], format="%m/%d/%Y %H:%M")
d["t"]=t; d["m"]=t.dt.hour*60+t.dt.minute
d["summer"]=t.dt.month.isin([6,7,8])
d["winter"]=t.dt.month.isin([1,2,12])
v=d.columns[5]
for lab in ("summer","winter"):
    s=d[d[lab]&(t.dt.weekday<5)]
    g=s.groupby("m")[v].median()
    print(lab, "median vol by raw label:", {f"{m//60:02d}:{m%60:02d}":int(g.get(m,0)) for m in [568,569,570,571,572,573, 478,479,480,481, 509,510,511]})
# labels at 17:00, 17:01 and 18:00 and 18:01 counts (weekday)
wk=d[t.dt.weekday<4]
for m in [1019,1020,1021,1079,1080,1081]:
    print(f"label {m//60:02d}:{m%60:02d} count (Mon-Thu):", int((wk.m==m).sum()))
# minute 16:00 close: CME equity index RTH 'settlement' at 16:00? volume spike near 16:00 / 15:59?
for lab in ("summer","winter"):
    s=d[d[lab]&(t.dt.weekday<5)]; g=s.groupby("m")[v].median()
    print(lab, {f"{m//60:02d}:{m%60:02d}":int(g.get(m,0)) for m in [958,959,960,961,962, 1005, 1013,1014,1015,1016]})
