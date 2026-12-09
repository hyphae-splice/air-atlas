#!/bin/bash
# Upload only the street-level NO2 files of windows FIRST..LAST (all years) from an existing d3 version folder, through
# the r2-release workflow (as stage_r2.sh, which copies whole folders). New window numbers are new paths on R2, so no
# cache purge is needed and the files already there are left alone.
# Usage: stage_r2_d3_new.sh <region> <version> <first> <last>    e.g. stage_r2_d3_new.sh europe v20261204 284 583
set -euo pipefail
reg=$1; ver=$2; a=$3; b=$4
src="/home/claude/dl/$reg/d3/$ver"; name="photos-d3-$reg-$a-$b"
rm -rf /tmp/stage && mkdir -p "/tmp/stage/$reg/d3/$ver" && cd /tmp/stage && git init -q -b "$name"
for yd in "$src"/*/; do
  y=$(basename "$yd"); mkdir -p "$reg/d3/$ver/$y"
  for i in $(seq "$a" "$b"); do [ -f "$yd/no2_$i.png" ] && cp "$yd/no2_$i.png" "$reg/d3/$ver/$y/"; done
done
echo "$(find . -name '*.png' | wc -l) images, $(du -sh "$reg" | cut -f1)"
git add -A && git -c user.name=claude -c user.email=noreply@anthropic.com commit -q -m "Staging: $reg d3 $ver windows $a-$b

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0114d8ouiWwzJtqFzdiTvzgV"
git remote add origin "$(git -C /home/claude/europe-air-map remote get-url origin)"
git push -q origin "$name"
gh api repos/hyphae-splice/air-atlas/actions/workflows/r2-release.yml/dispatches -f ref=main -f "inputs[branch]=$name"
echo "dispatched $name"
