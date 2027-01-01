# all.sh script tag
N=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/nk; cd /home/user/m
ls $N/long/c*.csv | xargs -P 4 -I{} sh -c 'b=$(basename {} .csv); timeout 280 node apex/validation/pine/run_pinets.mjs --script '$1' --data {} --tf 5 --symbol NQ --symbol-data '$N'/VXN.json='$N'/vxnA5.csv@5 --bars 30000 --out '$N'/long/'$2'_$b.json 2>&1 | grep -iE "^OK|error" | sed "s/^/$b /"'
