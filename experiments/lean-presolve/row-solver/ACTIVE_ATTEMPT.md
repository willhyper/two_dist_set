# Active Python-priority Lean attempt: SRG(36,14,4,6)

Started **2026-12-11T14:13:47.968624-08:00** from a fresh seed with **14 workers**, the generic Lean row solver and **original Python candidate priority**. No time or solution cap is imposed. The frozen runtime preflight verified first-triangle order **3 → 2 → 1 → 0** before starting the full search.

The preceding ascending-order attempt was stopped at the user's request after 103.04 hours with no harvested solutions. Its reporter is disabled and its logs/history remain preserved. That attempt used ascending candidate order 0 → 1 → 2 → 3 and is not the current process.

The corrected adapter retains Lean's native bounded-integer enumeration and restores Python's dynamic fork priorities only on solution-bearing paths. Exact candidate order matches on 1,000 target partial matrices (6,074 rows); the first 128 serial search states and ten control-quest serial solution sequences match. Component and pipeline CPU speedups remain about 3.6× and 3.2× respectively. Parallel task scheduling is still timing-dependent; a whole-quest speedup has not yet been established.

Hourly measurements and daily reports retain the five aligned panels, allocated key-table bytes, same-hour comparisons and solution milestones. Matrices are validated and fsynced immediately. Search termination triggers a final report. The old first 960 hours remain the reference; the old log first reported 90 solutions at 1,159,003 seconds (321.95 hours).

Runtime files and cron remain outside the repository in `problem_36_14_4_6_lean_python_order_20261211_141346` under `.srg_runs`. The source tree, adapter and executables are frozen copies. Initial configuration records `row_backend=lean`, `row_order=python`, Python canonicalization and single-thread BLAS. The launch manifest preserves actual file hashes; later branch switches do not change this run.

[Corrected launch manifest](results/python-order/active-attempt.json) · [Traversal correction and measurements](PYTHON_ORDER.md) · [Original first-960-hour baseline](../results/srg36-baseline/hourly.csv) · [Aborted ascending attempt](results/python-order/aborted-attempt.json)

Early observed result: six distinct validated graphs were durably saved by **64.08 seconds**. Their full canonical matrix set matches the six saved reference graphs. The original log first reported at least six graphs in its batch of ten at **189 seconds** (its preceding batch had five at 184 seconds). This is an early milestone comparison, not a full-run speedup estimate. See [the exactness/milestone check](results/python-order/early-harvest.json).
