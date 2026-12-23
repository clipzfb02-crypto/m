#!/usr/bin/env bash
# One helper machine: sets itself up from pinned public sources, runs its slices, pushes only sums and counts.
#   worker.sh K N   runs slices K, K+N, K+2N ... below 42
set -euo pipefail
K=$1; N=$2; B=claude/determined-lovelace-erktyz; ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"; cd "$ROOT"; H=apex/validation/headtohead; D=apex/validation/data
O="${H2H_REMOTE:-origin}"
trap 'echo "FAILED machine $K line $LINENO"' ERR
bash apex/APEX_TESTS/phase6/shard/bootstrap.sh --for gate > /tmp/boot.log 2>&1 || { tail -3 /tmp/boot.log; false; }
[ -d "$ROOT/.apexvenv-node" ] && export PATH="$ROOT/.apexvenv-node/node_modules/node-linux-x64/bin:$PATH"
R=$D/raw/nq-es-trader-5k-payout; REF=$(grep -A1 "fetch_sparse https://github.com/s-k-28/nq-es-trader-5k-payout " apex/validation/fetch_data.sh | tail -1 | grep -oE '[0-9a-f]{40}')
sums() { ( cd $D && printf '%s\n' "b5a1163a2f836f5bf9811014390a595e426550b097b84bf6c588f4fca5981263  NQL_1m.csv.gz" "580a1184faad0ea176ab39f5a5cee42ce1f42f7a7c4cec1011de343b96984615  NQL_5m.csv.gz" | sha256sum -c --status 2>/dev/null ); }
if ! sums; then
  for i in 1 2 3; do rm -rf "$R"; git -c gc.auto=0 clone -q --filter=blob:none --no-checkout https://github.com/s-k-28/nq-es-trader-5k-payout "$R" && git -C "$R" sparse-checkout set --no-cone /data/Dataset_NQ_1min_2022_2025.csv /README.md /LICENSE && git -C "$R" checkout -q --detach "$REF" && break; sleep 5; done
  .apexvenv/bin/python -I apex/validation/python/apexdata.py build --only NQL --raw $D/raw --out $D >> /tmp/boot.log 2>&1; git checkout -q -- apex/validation/data_catalog.json; sums
fi
for n in early apex v2 xau lfp; do for k in $(seq "$K" "$N" 41); do echo "$k $n"; done; done | xargs -P4 -L1 sh -c '.apexvenv/bin/python -I '$H'/slice.py run $0 --only $1' > /tmp/run.log 2>&1 || { tail -5 /tmp/run.log; false; }
# Only adds this machine's new files on top of the branch as it is now; a push that is not a fast-forward is refused by git and tried again.
T=$(mktemp -d); git ls-files -o "$H/results" | grep '\.json$' > "$T/list" || true
[ -s "$T/list" ] || { echo "DONE machine $K (nothing new)"; exit 0; }
tar cf "$T/r.tar" -T "$T/list"; xargs rm -f < "$T/list"
for i in $(seq 1 15); do
  git fetch -q --depth 50 "$O" "$B"; git checkout -q --detach FETCH_HEAD; tar xf "$T/r.tar"; git add -- $(cat "$T/list")
  git commit -q -m "Head-to-head: results of machine $K (sums and counts only)" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01LHSxJrY7ayMCWKn7R95Bj9"
  git push -q "$O" "HEAD:refs/heads/$B" 2>/dev/null && { echo "DONE machine $K: $(wc -l < "$T/list") files"; exit 0; }; sleep $((RANDOM % 8 + 2))
done
echo "FAILED machine $K: push"; exit 1
