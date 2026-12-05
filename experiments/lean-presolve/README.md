# Lean presolver for two_dist_set

The Python driver calls a compiled Lean executable once per parameter set. The answer `infeasible` ends the request before `solver._seed` or `solver.solve`. The answer `search` proceeds through the existing solver.

| File | Role |
| --- | --- |
| `SRGPresolve.lean` | Executable Boolean. For conference parameters, Mathlib's decision procedure checks the parity of prime exponents in the vertex count. |
| `SRGConference.lean` | Proves that a rejection contradicts the matrix equations satisfied by every SRG with the requested parameters. The proof uses Wang and Uskuplu's matrix congruence and Witt cancellation results. |
| `SRGMain.lean` | Exposes the Boolean to callers through a command-line executable. |
| `lean_srg_pilot.py` | Passes parameters to the executable and calls the original Python solver on `search`. |

## Build

From this folder, use Elan with the included `lean-toolchain` file. The optional cache command downloads the Mathlib modules used here.

```sh
MATHLIB_NO_CACHE_ON_UPDATE=1 lake update
lake exe cache get Mathlib.NumberTheory.SumTwoSquares Mathlib.NumberTheory.SumFourSquares \
  Mathlib.LinearAlgebra.Matrix.Block Mathlib.LinearAlgebra.Matrix.BilinearForm \
  Mathlib.LinearAlgebra.Matrix.Permutation Mathlib.LinearAlgebra.QuadraticForm.Prod \
  Mathlib.LinearAlgebra.Reflection Mathlib.Tactic.Module
lake build
```

## Run

```sh
.lake/build/bin/srg_presolve 21 10 4 5  # infeasible
.lake/build/bin/srg_presolve 13 6 2 3   # search

export PYTHONPATH=/path/to/two_dist_set/src
export OPENBLAS_NUM_THREADS=1
python lean_srg_pilot.py 21 10 4 5
python lean_srg_pilot.py 21 10 4 5 --baseline
python lean_srg_pilot.py 13 6 2 3
```

Use a Python environment with the project's dependencies installed. The pilot uses uncapped enumeration on a fallback, so the example positive input is intentionally small. A caller that only needs existence can keep the original solver's cap at one. A caller that enumerates graph classes can keep its current cap.

The rule covers conference parameters `(4t+1, 2t, t−1, t)` with `t > 0`. A conference graph requires its vertex count to be a sum of two integer squares. For 21, the prime 3 occurs to the first power and is 3 modulo 4, which rules out such a sum. The check is a necessary condition, so a passing input still needs the solver or a construction.

In the test run, the baseline solver made 221 calls to `advance` and 567 calls to `spectral.feasible` on `(21,10,4,5)`. The Lean presolver returned the same empty result with zero calls to either function. The positive control `(13,6,2,3)` returned the same single graph through both paths.

The prototype was exercised with `two_dist_set` at commit `183610845eb3b85172304e39820cf2114d232eff`. The graph-theoretic condition is Theorem 10.4.2 in Brouwer and Haemers, [Spectra of Graphs](https://aeb.win.tue.nl/2WF02/spectra.pdf). The imported formalization is described in [Wang and Uskuplu, ITP 2026](https://doi.org/10.4230/LIPIcs.ITP.2026.19).
