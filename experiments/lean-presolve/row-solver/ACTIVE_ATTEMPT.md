# Active Lean-row attempt: SRG(36,14,4,6)

Started 2026-12-07T07:03:37.799987-08:00 from a fresh seed with 14 workers, no time/solution cap, and the actual generic compiled Lean next-row backend. The previous conference-only restart remains stopped. The source tree, adapter and both compiled Lean executables were copied into a separate local run directory; later branch switches do not change this run. The launch record preserves their hashes.

The full search and exact shared deduplication remain the existing Python code. Python canonicalization, Python 3.9.6 and single-thread BLAS match the baseline settings. Faster completion is the objective, not an established whole-quest speedup; native row ordering and parallel scheduling can change when particular graphs are found.

Measurements are recorded hourly. Daily chat reports contain the standard five aligned panels, allocated key-table bytes, same-hour comparison values, and the latest reached solution-count milestone. Search termination triggers a final report. Complete matrices are validated and flushed to `solutions.jsonl` immediately.

The original first 960 hours remain the reference. Its log first reported 90 solutions at **1,159,003 seconds (321.95 hours)**. `comparison.csv` compares hourly state; `milestones.csv` compares first recorded/banked times for 1, 6, 51, 57, 59, 68, 72, 79, 90 and 180 solutions. Baseline times reflect its coarse progress reports and batched yields; new banked timestamps come from durable matrix records. The original 90 matrices were not all exported, so this is a count/time comparison, not an exact identity comparison with those 90 matrices.

Runtime files and cron remain outside the repository in `problem_36_14_4_6_lean_rows_20261207_070336` under the local `.srg_runs` directory. The active solver command explicitly includes `--row-backend lean --row-server .../row-solver/srg_rows`. Fourteen native Lean child processes were observed after launch. Hour-zero chart, same-hour CSV and milestone CSV were generated, and the existing chat transport passed a read-only probe.

[Launch record and hashes](results/active-attempt.json) · [Backend measurements](README.md) · [Original 960-hour baseline](../results/srg36-baseline/hourly.csv)
