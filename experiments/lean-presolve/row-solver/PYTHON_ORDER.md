# Restore Python traversal priority in the Lean-backed solver

Neither traversal order is mathematically privileged. For this solver the established Python priority is the practical reference: it reached solutions early and permits a fairer comparison. The ascending native order visited a different large subtree first.

The previous ascending-order attempt was aborted at the user's request after approximately **103.04 hours**, with **zero solutions**. Its raw history, final chart and deduplication measurements remain in its separate local directory. Its daily reporter is disabled. See [abort record](results/python-order/aborted-attempt.json).

## Correction

Lean still enumerates the complete bounded integer answer set. The Python adapter then applies **the original Python decision-tree priority** to those answers. It invokes the existing propagator and minimum-bound fork rule only along solution-bearing paths, skipping empty subtrees already rejected by Lean. It does not call the original Python row search again.

The original row search pushes fork values in ascending order onto a LIFO stack, so larger values are visited first. Dynamic propagation can change the chosen variable. Consequently, merely reversing Lean's output or sorting rows lexicographically cannot generally reproduce Python's order.

The correction partitions answers at each original fork and recursively restores that fork's descending visit order. Zero/one-answer questions need no ordering work. Nothing is hardcoded for SRG(36,14,4,6) or for a preferred triangle type. This remains a **generic Lean row backend with the established Python traversal policy**. The actual root order on this quest is now **3 → 2 → 1 → 0** common neighbours of the first triangle.

## Verification

- All **6,074 candidate rows** from **1,000 actual target partial matrices** match Python byte-for-byte **in exact order**.
- The first **128 serial search states** are identical, including entire partial matrices and visitation order.
- Ten completed control quests match the database and Python's serial solution sequence.
- All 204 prefixes of six saved target graphs preserve their known continuation and the full ordered candidate list.
- The existing macOS two-worker spawn control passes.

These are finite regression checks, not a formal refinement proof of the adapter or a completed SRG36 enumeration. The arithmetic lemmas and native engine are unchanged. Fourteen-worker scheduling and time-slice boundaries remain timing-dependent, so parallel event order need not be identical even with matching candidate priority.

## Updated measurements

| Workload | Python CPU | Corrected Lean-backed CPU | Speedup |
| --- | ---: | ---: | ---: |
| 1,000 matched target row extensions, one trial per mode | 84.079 s | 23.282 s | 3.61× |
| 99 matched expansions including spectral checks and canonicalization, median of three paired trials | 8.302 s | 2.600 s | 3.19× |

CPU includes Python ordering work, Lean process startup, IPC and reaped native child CPU. Python 3.9.6, Python canonicalization and single-thread BLAS match the baseline settings on the M4 Pro Mac mini. These are component/pipeline timings and do not establish a whole-quest completion speedup.

Earlier figures in the original prototype report refer to its ascending-order version. The additional priority restoration cost is included above. Original source modules under `src/srg/` remain unchanged.

## Reproduce

From the repository root with project dependencies:

```sh
PYTHONPATH=src SRG_CANON_BACKEND=python OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
python experiments/lean-presolve/row-solver/validate_rows.py

PYTHONPATH=src SRG_CANON_BACKEND=python OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
python experiments/lean-presolve/row-solver/check_python_order.py

python experiments/lean-presolve/row-solver/benchmark_rows.py
```

New results are stored in `results/python-order/`, preserving the initial prototype measurements. The launcher flag remains `--row-backend lean`; its row output now preserves Python priority by default.

[Ordered-row and search-trace checks](results/python-order/order-check.json) · [Pipeline timings](results/python-order/pipeline-summary.json) · [Control validation](results/python-order/validation.json)
