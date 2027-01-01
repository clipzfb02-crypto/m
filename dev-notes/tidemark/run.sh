# run.sh data tf bars out [extra]
N=/tmp/claude-0/-home-user-m/7ce60006-3639-59b1-8cd3-87355409d58a/scratchpad/nk; cd /home/user/m
timeout 115 node apex/validation/pine/run_pinets.mjs --script ${SC:-indicators/tidemark.pine} --data $N/$1.csv --tf $2 --symbol ${SYM:-NQ} --symbol-data $N/${IX:-VXN}.json=$N/${VF:-vxn5}.csv@${VT:-5} --bars $3 --drawings --out $N/$4.json "${@:5}" 2>&1 | tail -${T:-12}
