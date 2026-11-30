# results/

Output of the runs. The content is **not in git** (except this file); copy it off the GPU server with `scripts/sync_results.sh`.

```text
results/
├── verdict/<run>/          # experiments of the paper (experiments/verdict/), exported to experiments/verdict/runs/
└── work/<clip_id>/         # per-clip working folders of the pipeline (stage cache, not synced)
```

The runs that the paper tables are computed from are exported into [`../experiments/verdict/runs/`](../experiments/verdict/runs/) with `experiments/verdict/export_runs.py`, so the tables can be rescored without the server. Every reported number must trace back to a run whose `config.json` records a clean commit.
