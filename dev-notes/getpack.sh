#!/bin/bash
# getpack.sh K...: fetch shard packages into $S/shK, unpack, compare harness with this checkout, print counts
S=${S:-/tmp/claude-0/s/987778301120/scratchpad}; cd /home/user/m
for k in "$@"; do b=claude/determined-lovelace-erktyz-shard-$k; git fetch -q origin +refs/heads/$b:refs/remotes/origin/$b || { echo "$k none"; continue; }
rm -rf $S/sh$k; mkdir -p $S/sh$k/x; git archive origin/$b phase6_shard | tar -x -C $S/sh$k --no-same-owner
cat $S/sh$k/phase6_shard/part-* | tar -xJ -C $S/sh$k/x --no-same-owner
python3 -I - $S/sh$k/x/SHARD.json $k "$(git log -1 --format=%cd --date=format:%H:%M origin/$b)" <<'P'
import json,sys,collections,hashlib,os
d=json.load(open(sys.argv[1])); r=d["rows"]; r=list(r.values()) if isinstance(r,dict) else r
hs=d.get("header",d)["harness"]
def sha(p):
    for q in(p,"apex/APEX_TESTS/phase6/"+p,"apex/APEX_TESTS/"+p):
        if os.path.isfile(q): return hashlib.sha256(open(q,"rb").read()).hexdigest()
old=[n for n,v in hs.items() if (v.get("sha256") if isinstance(v,dict) else v)!=sha((v.get("path") if isinstance(v,dict) else n) or n)]
print("shard",sys.argv[2],"pushed",sys.argv[3],dict(collections.Counter(x["status"] for x in r)),"unfinished",len(d["unfinished"]),"HARNESS","CURRENT" if not old else "OLD "+",".join(old[:4]))
for x in r:
    if x["status"] not in("PASS","DONE","REPORT"): print("   ",x["status"],x["id"],str(x.get("reason"))[:220])
P
done
