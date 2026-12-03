#!/usr/bin/env bash
# Save /tmp/out.csv as <dir>/<name> on the monitor-data branch (several jobs may push at once, so retry).
set -u; dir=$1; name=$2
git sparse-checkout disable >/dev/null 2>&1 || true
[ -s /tmp/out.csv ] || { echo "no output to save"; exit 0; }
git config user.name "github-actions[bot]"; git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5 6 7 8; do
  if git fetch -q origin monitor-data 2>/dev/null; then git checkout -qf -B monitor-data origin/monitor-data; else git checkout -qf --orphan monitor-data; git rm -rq --cached . >/dev/null 2>&1; git clean -fdq; fi
  mkdir -p "$dir" && cp /tmp/out.csv "$dir/$name" && git add "$dir/$name"
  if git diff --cached --quiet; then echo "unchanged"; exit 0; fi
  git commit -qm "$dir/$name" && git push -q origin monitor-data && { echo "saved $dir/$name"; exit 0; }
  sleep $((RANDOM % 30 + 5))
done
echo "::error::could not save $dir/$name"; exit 1
