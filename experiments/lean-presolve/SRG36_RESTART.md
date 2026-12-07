# SRG(36,14,4,6): stopped attempt and Lean-enabled restart

**Update:** The conference-only restart described below was also stopped at the user’s request after 567.93 seconds, with six matrices durably saved. Its daily reporter is disabled. A [generic Lean next-row backend](row-solver/README.md) has since been built and benchmarked; no full quest has been started with that backend.

The first attempt was stopped by the user after approximately 966.84 hours because enumeration was taking too long. It reported 90 of the expected 180 graphs and did **not** exhaust the search. This is an unsuccessful attempt to complete enumeration, not a non-existence result. Existence was already established by banked matrices.

## Preserved first 960 hours

The local run directory retains the original raw log, all hourly samples, harvest timestamps, deduplication history and charts. Portable data are committed in [results/srg36-baseline](results/srg36-baseline):

| Metric at hour 960 | Value |
| --- | ---: |
| Reported harvested graphs | 90 / 180 expected |
| Pending matrices on master stack | 8,029 |
| Retained canonical keys | 304,283,353 |
| Cumulative duplicate hits | 229,131,188 |
| Allocated packed key tables | 24,619,314,240 bytes (22.93 GiB) |
| Key payload | 12,708,668,241 bytes (11.84 GiB) |
| Combined RSS | 23.753 GiB |
| Duplicate hits in last hourly interval | 0 |

There are 961 snapshots including hour zero. The final stop snapshot is separate from the fixed 960-hour comparison window. Pending excludes worker-local stacks. Local counters may lag until worker slices return. The historical field `explored` is a solver-reported counter, not a count inferred from pending or key storage.

## Lessons from the attempt

1. **Finding solutions and completing enumeration are different costs.** The run reached 90 reported solutions by hour 336 and added none through hour 960. That does not prove the remaining branches contain no solutions or justify calling the enumeration complete.
2. **Deduplication effectiveness varies greatly by depth.** At hour 960, row 10 retained 206,388,931 keys and rejected 216,171,168 candidates; row 11 retained 55,505,307 keys with only 771 duplicate hits (about 0.0014% of its candidates). Row-11 tables alone allocated 6,361,426,240 bytes. These measurements motivate testing depth-specific storage policies separately; no keys are evicted in this restart.
3. **Cumulative totals hide the current search regime.** Overall duplicate rejection was about 43%, yet the last hourly interval had no recorded duplicate hits. Per-hour, per-row deltas remain necessary; worker-local reporting lag limits the interpretation of an individual interval.
4. **RSS and allocation answer different questions.** Preserve table bytes and payload bytes alongside RSS. RSS can shrink through compression or paging even while tables grow.
5. **Persist each harvested matrix immediately.** The old builder kept its `found` list only in memory until normal return. The process reported 90 graphs, but only six previously banked matrices were durably available. macOS denied debugger attachment, so the additional in-memory matrices could not be exported before stopping. The 90 count must not be represented as 90 saved solutions. The new launcher validates each yielded matrix and appends its full matrix and timestamp to `solutions.jsonl`, flushes and fsyncs before proceeding. It also handles SIGINT/SIGTERM at the next progress callback.
6. **Large telemetry logs need restraint.** The old progress log reached approximately 12 GB. The new launcher retains full metric lines every minute and on harvests/final state, while the solver's callback cadence and hourly snapshots remain unchanged.

## Lean's role and comparison limits

The verified Lean presolver is called **once before search**. Its conference rule rejects `(21,10,4,5)` and passes `(13,6,2,3)`, as validated in [the Mac mini pilot](MAC_MINI_RESULTS.md).

For `(36,14,4,6)`, `IsConference` is false and the executable returns `search`. This rule provides **no search pruning for this quest**. It is not a row-level feasibility oracle, SDP solver, or improved canonicalizer. Restarting with this precheck alone has no expected algorithmic speedup. Any measured differences must not be attributed to Lean pruning.

The fresh run starts from the seed with an empty dedup store. It uses 14 workers, Python 3.9.6, the Python canonicalizer (explicitly forced), single-thread BLAS and no solution/time cap. The original run used source commit `0a0c4905d29e639f0aa831812eceddc40723ee4a`. Between that commit and the restart's base `44bc326`, the only solver source changes are optional Rust dispatch/binding; forcing the Python backend retains the original canonicalizer. Neither the original solver implementation nor the database is modified for this experiment.

Hourly snapshots and daily chat reports retain the five aligned panels: harvested solutions, pending matrices by rows built, hourly duplicate-hit deltas by rows built, retained keys by rows built, and RSS. Each snapshot also produces `comparison.csv` against the same elapsed hour in the preserved baseline, through hour 960. Reports link that file and state the same-hour baseline. Parallel scheduling, background load, logging and per-solution persistence prevent bit-for-bit search-order or timing guarantees. More retained keys alone is not a speedup.

The runtime uses a frozen source copy and launcher, isolated from future branch switches. Run paths, PIDs, hashes, source revision and actual Lean decision are recorded in its manifest and `lean_precheck.json`. Monitoring and cron configuration remain outside the repository.

## Validation

- New launcher rejects `(21,10,4,5)` before search and records zero solutions.
- Two-worker positive control `(13,6,2,3)` exhausts its search, fsyncs one complete matrix, and its full canonical matrix matches the banked graph exactly.
- Original Lean proof build and Mac mini pilot validation remain recorded in `results/`.
- A separate two-worker SIGTERM test stops cleanly at a progress callback, records an incomplete state and returns successfully.
- `run_observed_quest.py` uses explicit matrix checks active under `python -O`.

Start a new isolated recorder-managed run using the launcher command (the run directory must not have a previous `runner-start.json`):

```sh
PYTHONPATH=src SRG_CANON_BACKEND=python OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONHASHSEED=0 \
python -O experiments/lean-presolve/run_observed_quest.py 36 14 4 6 \
  --workers 14 --run-dir "$HOME/.srg_runs/new_unique_run" \
  --presolver experiments/lean-presolve/.lake/build/bin/srg_presolve
```
