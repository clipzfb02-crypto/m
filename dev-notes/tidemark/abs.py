import json,sys,pandas as pd
d=json.load(open(sys.argv[1])); t=d["times"]; f=lambda x:pd.to_datetime(x,unit="ms",utc=True).tz_convert("America/New_York").strftime("%m-%d %H:%M")
L=[l for l in d["drawings"]["labels"] if "absorbed here" in l["tooltip"]]; print("dots",len(L)); [print(f(t[l["x"]]),l["x"],l["y"],l["tooltip"][:70].replace("\n"," ")) for l in L]
