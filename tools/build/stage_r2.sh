#!/bin/bash
# Stage finished photo folders on a temporary branch and start the r2-release workflow, which uploads them to R2
# and deletes the branch. Usage: stage_r2.sh <batch-name> <folder relative to /home/claude/dl> [...]   e.g. stage_r2.sh tlh-2022 tlh/2022
set -euo pipefail
name="photos-$1"; shift
rm -rf /tmp/stage && mkdir /tmp/stage && cd /tmp/stage && git init -q -b "$name"
for d in "$@"; do mkdir -p "$(dirname "$d")"; cp -r "/home/claude/dl/$d" "$(dirname "$d")/"; done
echo "$(find . -name '*.avif' -o -name '*.png' -o -name '*.webp' | wc -l) images"
git add -A && git -c user.name=claude -c user.email=noreply@anthropic.com commit -q -m "Staging: $*

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0114d8ouiWwzJtqFzdiTvzgV"
git remote add origin "$(git -C /home/claude/europe-air-map remote get-url origin)"
git push -q origin "$name"
gh api repos/hyphae-splice/air-atlas/actions/workflows/r2-release.yml/dispatches -f ref=main -f "inputs[branch]=$name"
echo "dispatched $name"
