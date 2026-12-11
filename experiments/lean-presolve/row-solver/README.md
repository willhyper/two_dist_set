# Generic Lean row solver — measured on SRG(36,14,4,6)

**Traversal correction:** The default Lean-backed adapter now preserves Python's exact candidate priority. The previous ascending-order long run was aborted after 103.04 hours with zero solutions. Updated tests verify ordered rows and serial search states; corrected row-generation and pipeline CPU speedups are about 3.6× and 3.2×. See [the correction and measurements](PYTHON_ORDER.md). Initial prototype figures below describe the earlier ascending-order implementation.

**This backend helps the target problem's measured row-expansion workload. It is generic, not a conference-graph rule and not a theorem tailored to (36,14,4,6).** The previous ineffective restart is stopped, its daily reporter is disabled, and its six complete matrices were saved. The user subsequently authorized a [full restart using this backend](ACTIVE_ATTEMPT.md), with hourly measurements and daily reports.

## What is implemented

`RowSolver.lean` is a native Lean bounded-integer constraint solver. For variables `0 ≤ xᵢ ≤ capᵢ`, it exhaustively solves a system of equations whose coefficients are 0 or 1. It uses exact arbitrary-precision natural arithmetic and bit masks, with no floating-point arithmetic, search timeout, probabilistic hashing, or canonicalization budget.

For an SRG partial matrix, the existing `Question.from_matrix` produces the next-row degree/common-neighbour equations. The Python adapter groups identical columns, sends their capacities and equations to a persistent compiled Lean process, and expands returned counts into candidate binary rows. The graph traversal, spectral checks, exact canonical keys and shared deduplication remain the existing Python implementation. This is a **Lean next-row solver inside the Python graph enumerator**, not an entirely Lean SRG enumerator.

| Component | Scope | Helps (36,14,4,6)? |
| --- | --- | --- |
| Earlier conference presolver | `(4t+1,2t,t−1,t)` and a sum-of-two-squares necessary condition | No; returns `search` |
| New Lean row solver | Generic bounded integer systems with binary coefficients; applicable to SRG next-row questions | Yes on the measured target workload |

No constant 36, 14, 4 or 6 appears in the Lean engine or Python adapter. Target parameters occur in measurement scripts and fixtures only. Generic does not mean universally faster: very small quests can be dominated by IPC and executable startup.

## Exact pruning and search rules

- Reject an equation when its remaining capacities cannot reach its right-hand side.
- Tighten each variable's upper bound to the right-hand side of any containing equation.
- Force all variables in a zero-budget equation to zero; force all to capacity when the budget equals total remaining capacity.
- Subtract an equation from another only when its variable set is contained in the other; reject negative residuals explicitly before natural subtraction.
- Fix singleton equations and branch exhaustively over the remaining bounded variable values.

These rules accelerate the integer row problem. They are not a new graph-specific non-existence theorem, and the measured candidate row sets are unchanged. Candidate enumeration order can differ, which can affect solution discovery order in a later parallel run.

## Mac mini measurements

Apple M4 Pro, 14 cores, 64 GiB; Python 3.9.6, NumPy 2.0.2, Lean 4.27.0. Python canonicalization and single-thread BLAS were fixed. The earlier graph quests were stopped.

| Workload | Inputs | Python CPU | Lean CPU | CPU speedup |
| --- | ---: | ---: | ---: | ---: |
| Next-row extension on actual target partial matrices | 1,000 | 85.575 s | 21.090 s | **4.06×** |
| Extension + unchanged spectral filtering + canonicalization | 99 | 8.466 s | 2.429 s | **3.49×** |

The first comparison has one finished trial per mode and exactly **6,074 identical candidate rows**. The corpus is the first 1,000 serial baseline expansions, with built-row distribution: 2:1, 3:3, 4:1, 5:2, 6:1, 7:18, 8:1, 9:166, 10:502, 11:303, 12:2.

The second comparison uses three sequential paired trials per mode, alternates mode order, and reports medians. It samples the corpus across its full index range plus the earliest shallow nodes, yielding 99 fixed inputs and 1,114 identical candidate rows. Full accepted rows and canonical keys after spectral filtering also match. Input matrices are fixed across both modes, so candidate ordering cannot change the work selected for these comparisons.

Both CPU figures include Python, the compiled Lean child, startup of that child, JSON communication and output-equation checks. The child is closed and reaped before reading CPU totals. Interpreter/module imports and fixture loading are excluded. These are serial component/pipeline measurements. **They are not a completed quest, a measured 14-worker speedup, or evidence that 960 hours becomes 960 divided by these ratios.** Deduplication, shared-manager communication, search scheduling and changing branch difficulty remain relevant.

The original spectral code emits floating-point RuntimeWarnings on some inputs in both modes. It was not changed; the measured filtering decisions agree. The new Lean row engine itself uses no floating point.

## Validation and proof boundary

- 1,000 reproducible random bounded systems match independent brute-force enumeration, including empty/inconsistent systems and zero capacities.
- Ten quests have complete canonical solution sets equal to the stored database through both backends, including zero-solution cases. These are recorded in `results/validation.json`; this is not the full 29-quest benchmark suite.
- Every candidate next row matches Python on the 1,000 target partial matrices.
- All 204 prefixes of the six saved target graphs have identical candidate sets; the known continuation must remain present.
- macOS spawn-worker and durable-launcher positive controls return the exact banked graph for (13,6,2,3). Each harvested matrix passes `PartialSRG.solved()`; the launcher records it before continuing.
- Protocol failures raise an error and never silently become a rejected search branch.

`RowBounds.lean` contains Lean-kernel-checked arithmetic lemmas for the capacity, forcing and contained-equation rules. `lake build` succeeds without `sorryAx`; the printed dependencies use only standard Lean axioms. **There is not yet an end-to-end refinement proof connecting the mutable Array search, grouping/IPC bridge and full SRG enumeration to those lemmas.** The implementation's completeness is tested by independent brute force and exact differential comparisons, not claimed as a Lean-certified enumeration theorem.

## Build and use

From this directory:

```sh
lake build
```

No Mathlib dependency is needed for this new package. The enclosing project pins Lean 4.27.0, and this directory also carries that toolchain pin. `.lake/` contains generated binaries and is ignored.

A generic system `x₀+x₁=2, x₀=1, 0≤xᵢ≤2` can be sent as one JSON line:

```sh
printf '%s\n' '{"masks":[3,1],"rhs":[2,1],"caps":[2,2]}' | .lake/build/bin/srg_rows
# [[1,1]]
```

To use the backend for a user-requested run, build the enclosing conference presolver as in its original README, then run from the repository root:

```sh
PYTHONPATH=src SRG_CANON_BACKEND=python OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONHASHSEED=0 \
python -O experiments/lean-presolve/run_observed_quest.py 36 14 4 6 \
  --workers 14 --row-backend lean \
  --run-dir "$HOME/.srg_runs/new_unique_lean_rows_run" \
  --presolver experiments/lean-presolve/.lake/build/bin/srg_presolve
```

The `--row-backend lean` flag enables the new solver. The older conference precheck is independent and still returns `search` for this quest. The default row backend remains Python. No original `src/srg/` files or original attachment files were changed.

For parallel runs, each worker reuses one Lean process within a search slice. The process is reaped at the slice boundary so `parallel.worker_cpu_seconds` includes its native CPU time. Serial calls reuse one process until explicitly closed.

## Reproduce the checks and measurements

From the repository root using a Python environment with project dependencies:

```sh
PYTHONPATH=src SRG_CANON_BACKEND=python OPENBLAS_NUM_THREADS=1 \
python experiments/lean-presolve/row-solver/validate_rows.py

python experiments/lean-presolve/row-solver/benchmark_rows.py
```

The paired benchmark sets its own source path, canonical backend, BLAS threads and hash seed. `measure_rows.py --collect 1000` reconstructs the target corpus with the original row solver; collection is a bounded measurement, not a complete enumeration. The committed fixtures allow rerunning without another search.

- [Pipeline summary](results/pipeline-summary.json), [row-only summary](results/rows-summary.json), [CSV](results/summary.csv)
- [Validation](results/validation.json), [build/proof output](results/build.log), [environment and source hashes](results/provenance.json)
- [Stopped previous run](results/stopped-run.json), [saved target matrices](results/target-solutions.json)
