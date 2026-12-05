#!/usr/bin/env bash
# Commits and pushes any changes every INTERVAL seconds (default 600) so work survives a lost session.
cd "$(git rev-parse --show-toplevel)" || exit 1
INTERVAL=${1:-600}
BR=$(git branch --show-current)
while true; do
  if [ -n "$(git status --porcelain)" ]; then
    git add -A && git commit -q -m "Autosave $(date -u +%Y-%m-%dT%H:%MZ)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01X8Hq38MSzpHDDr8Rb373EM"
    for i in 1 2 3 4; do git push -q -u origin "$BR" && break; sleep $((2**i)); done
  fi
  sleep "$INTERVAL"
done
