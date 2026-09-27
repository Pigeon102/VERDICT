#!/usr/bin/env bash
# Copy results/ and trained checkpoints off the GPU server, so a server reset
# or expiry does not lose them (lesson from the E2 server).
#
#   REMOTE=gdrive:VERDICT scripts/sync_results.sh          # rclone remote (configure once: rclone config)
#   REMOTE=user@host:/backup/VERDICT scripts/sync_results.sh   # or any rsync target
#
# Only copies (never deletes on the remote). Run from cron every hour during training:
#   0 * * * * cd /path/to/VERDICT && REMOTE=gdrive:VERDICT scripts/sync_results.sh >> logs/sync.log 2>&1
set -euo pipefail

: "${REMOTE:?set REMOTE, e.g. REMOTE=gdrive:VERDICT}"
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

if [[ "$REMOTE" == *:* && "$REMOTE" != *@* ]] && command -v rclone >/dev/null; then
  rclone copy results "$REMOTE/results" --exclude "work/**" --progress
  rclone copy checkpoints "$REMOTE/checkpoints" --progress
else
  rsync -av --exclude 'work/' results/ "$REMOTE/results/"
  rsync -av checkpoints/ "$REMOTE/checkpoints/"
fi
echo "[$(date)] synced results/ and checkpoints/ to $REMOTE"
