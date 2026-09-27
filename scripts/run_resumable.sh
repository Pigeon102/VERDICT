#!/usr/bin/env bash
# Run a long job so it survives disconnects and restarts after crashes.
#
#   scripts/run_resumable.sh <name> <command...>
#   scripts/run_resumable.sh x1a python experiments/x1_detector/run.py --variant x1a_main
#
# - runs inside tmux session <name> (reattach: tmux attach -t <name>)
# - logs to logs/<name>.log
# - if the command exits non-zero, waits 60 s and retries (max RETRIES, default 20)
# The command itself must resume from its last checkpoint (ultralytics: resume=True on last.pt).
set -euo pipefail

name="$1"; shift
retries="${RETRIES:-20}"
root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$root/logs"
log="$root/logs/$name.log"
runner="$root/logs/$name.run.sh"

if tmux has-session -t "$name" 2>/dev/null; then
  echo "tmux session '$name' already exists; attach with: tmux attach -t $name"; exit 1
fi

{
  echo "#!/usr/bin/env bash"
  echo "cd $(printf '%q' "$root")"
  echo "for i in \$(seq 1 $retries); do"
  echo "  echo \"[\$(date)] attempt \$i\" >> $(printf '%q' "$log")"
  echo "  if $(printf '%q ' "$@") >> $(printf '%q' "$log") 2>&1; then echo \"[\$(date)] done\" >> $(printf '%q' "$log"); exit 0; fi"
  echo "  echo \"[\$(date)] failed, retry in 60s\" >> $(printf '%q' "$log"); sleep 60"
  echo "done"
} > "$runner"
chmod +x "$runner"

tmux new-session -d -s "$name" "$runner"
echo "started '$name' -> $log (tmux attach -t $name)"
