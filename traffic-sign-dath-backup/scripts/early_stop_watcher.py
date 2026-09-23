"""
External early-stopping watcher for D-FINE / RT-DETRv4 style training runs.

Neither repo has native early stopping (they always run the full configured
epoch schedule). Rather than editing their training loop internals -- which
have non-trivial stop_epoch/EMA-restart/two-stage-checkpoint logic tied to
the total epoch count -- this watches the per-epoch `log.txt` they already
write (one JSON line per epoch, with `test_coco_eval_bbox` = the standard
12-element COCO stats list, index 0 = mAP50:95) and sends SIGTERM to the
training process once `patience` epochs have passed with no improvement.
Checkpoints already saved (best_stg1/2.pth, last.pth) remain valid.

Usage:
  python early_stop_watcher.py <output_dir> <pid> [--patience 15] [--min-delta 0.001]
"""
import argparse
import json
import os
import signal
import time

parser = argparse.ArgumentParser()
parser.add_argument("output_dir")
parser.add_argument("pid", type=int)
parser.add_argument("--patience", type=int, default=15)
parser.add_argument("--min-delta", type=float, default=0.001)
parser.add_argument("--poll-seconds", type=float, default=20.0)
args = parser.parse_args()

log_path = os.path.join(args.output_dir, "log.txt")
best_score = -1.0
best_epoch = -1
seen_epochs = set()

print(f"[early-stop] watching {log_path} for pid {args.pid}, patience={args.patience}")

while True:
    time.sleep(args.poll_seconds)

    # Stop watching once the training process itself has exited.
    try:
        os.kill(args.pid, 0)
    except OSError:
        print("[early-stop] training process already exited, watcher stopping.")
        break

    if not os.path.exists(log_path):
        continue

    with open(log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        epoch = rec.get("epoch")
        if epoch is None or epoch in seen_epochs:
            continue
        seen_epochs.add(epoch)

        stats = rec.get("test_coco_eval_bbox")
        if not stats:
            continue
        score = stats[0]  # mAP50:95

        if score > best_score + args.min_delta:
            best_score = score
            best_epoch = epoch
            print(f"[early-stop] epoch {epoch}: new best mAP50:95={score:.4f}")
        else:
            print(f"[early-stop] epoch {epoch}: mAP50:95={score:.4f} (best {best_score:.4f} @ epoch {best_epoch})")

        if epoch - best_epoch >= args.patience:
            print(
                f"[early-stop] no improvement for {args.patience} epochs "
                f"(best {best_score:.4f} @ epoch {best_epoch}, now at epoch {epoch}). "
                f"Sending SIGTERM to pid {args.pid}."
            )
            try:
                os.kill(args.pid, signal.SIGTERM)
            except OSError:
                pass
            raise SystemExit(0)
