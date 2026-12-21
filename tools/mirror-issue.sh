#!/bin/sh
# Check every mirror in the lock files and keep one GitHub issue about the failed ones.
# Needs gh with GH_TOKEN and GH_REPO; RUN_URL is linked from the issue.
set -eu
label=dead-mirror
log=$(mktemp) body=$(mktemp)
trap 'rm -f "$log" "$body"' EXIT

status=0
"${PYTHON:-python3}" tools/fetch.py --lock assets.lock --lock nonfree/assets.lock --check-mirrors >"$log" 2>&1 || status=$?
cat "$log"
issue=$(gh issue list --state open --label "$label" --limit 1 --json number --jq '.[0].number // empty')

if [ "$status" -eq 0 ]; then
  [ -z "$issue" ] || gh issue close "$issue" --comment "Every mirror passed in [this run]($RUN_URL)."
  exit 0
fi

failed=$(grep ': FAIL ' "$log" || true)
{
  echo "These mirrors in \`assets.lock\` or \`nonfree/assets.lock\` failed the download or checksum test in [this run]($RUN_URL)."
  echo
  echo '```'
  # Without a FAIL line the check itself crashed
  if [ -n "$failed" ]; then echo "$failed"; else tail -n 20 "$log"; fi
  echo '```'
} >"$body"

if [ -n "$issue" ]; then
  gh issue comment "$issue" --body-file "$body"
else
  gh label create "$label" --description "A download mirror in a lock file fails" --color d73a4a --force
  gh issue create --title "Dead mirrors in the lock files" --label "$label" --body-file "$body"
fi
