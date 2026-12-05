"""Reproduce the attached Lean pilot with counters, CPU timings, and exactness checks.

Run from an environment with two_dist_set dependencies:
  PYTHONPATH=../../src python measure_mac_mini.py --output results/mac-mini.json
Timing excludes post-search validation. CPU includes the compiled Lean child.
The original solver modules are instrumented only within fresh child processes.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QUESTS = [(21, 10, 4, 5), (13, 6, 2, 3)]


def total_cpu():
    child = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + child.ru_utime + child.ru_stime


def worker(args):
    from srg import canon, database, solver, spectral
    from srg.model import PartialSRG
    spec = importlib.util.spec_from_file_location('lean_pilot', HERE/'lean_srg_pilot.py')
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    counts = dict(seed_calls=0, advance_calls=0, spectral_feasible_calls=0)
    def wrap(module, name, counter):
        original = getattr(module, name)
        def counted(*pos, **kw):
            counts[counter] += 1
            return original(*pos, **kw)
        setattr(module, name, counted)
    wrap(solver, '_seed', 'seed_calls')
    wrap(solver, 'advance', 'advance_calls')
    wrap(spectral, 'feasible', 'spectral_feasible_calls')
    executable = HERE/'.lake/build/bin/srg_presolve'
    before, cpu_before = time.perf_counter(), total_cpu()
    found = pilot.solve(tuple(args.quest), executable if args.mode == 'lean' else None)
    cpu, wall = total_cpu()-cpu_before, time.perf_counter()-before
    # A binary matrix must satisfy the exact SRG equations. Compare complete
    # canonical matrices, rather than hashes or graph counts, against the bank.
    assert all(PartialSRG(m).solved() for m in found)
    actual = [canon.canonical_matrix(m).tobytes().hex() for m in found]
    expected = [canon.canonical_matrix(m).tobytes().hex()
                for m in database.get_solutions(*args.quest)]
    assert len(actual) == len(set(actual)), 'duplicate graph classes'
    assert set(actual) == set(expected), 'solution set differs from database'
    result = dict(quest=args.quest, mode=args.mode, solutions=len(found), exact=True,
                  canonical_solutions=sorted(actual), counts=counts,
                  solve_cpu_sec=cpu, solve_wall_sec=wall, canonical_backend=canon.CANON_BACKEND)
    print(json.dumps(result), flush=True)


def main(args):
    env = dict(os.environ, PYTHONPATH=str(ROOT/'src'), SRG_CANON_BACKEND='python',
               OPENBLAS_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1', PYTHONHASHSEED='0')
    records = []
    for quest in QUESTS:
        for trial in range(args.repeats):
            # Alternate order to reduce one systematic source of timing bias.
            for mode in (['baseline', 'lean'] if trial % 2 == 0 else ['lean', 'baseline']):
                command = [sys.executable, str(Path(__file__).resolve()), '--worker',
                           '--mode', mode, '--quest', *map(str, quest)]
                started = time.perf_counter()
                process = subprocess.run(command, env=env, cwd=str(ROOT),
                                         capture_output=True, text=True, check=True)
                record = json.loads(process.stdout)
                record.update(trial=trial+1, process_wall_sec=time.perf_counter()-started)
                records.append(record)
    summaries = []
    for quest in QUESTS:
        for mode in ['baseline', 'lean']:
            group = [r for r in records if r['quest'] == list(quest) and r['mode'] == mode]
            assert len({json.dumps(r['counts'], sort_keys=True) for r in group}) == 1
            assert len({json.dumps(r['canonical_solutions']) for r in group}) == 1
            summaries.append(dict(quest=quest, mode=mode, trials=len(group), exact=True,
                 solutions=group[0]['solutions'], counts=group[0]['counts'],
                 median_solve_cpu_sec=statistics.median(r['solve_cpu_sec'] for r in group),
                 median_solve_wall_sec=statistics.median(r['solve_wall_sec'] for r in group),
                 median_process_wall_sec=statistics.median(r['process_wall_sec'] for r in group)))
    for quest in QUESTS:
        pair = [r for r in records if r['quest'] == list(quest)]
        assert len({json.dumps(r['canonical_solutions']) for r in pair}) == 1
    pilot_files = ['README.md', 'SRGConference.lean', 'SRGMain.lean', 'SRGPresolve.lean',
                   'lakefile.lean', 'lake-manifest.json', 'lean-toolchain', 'lean_srg_pilot.py']
    result = dict(schema_version=1, python=sys.version.split()[0], platform=platform.platform(),
        solver_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=str(ROOT),text=True).strip(),
        repeats=args.repeats, single_thread_blas=True, canonical_backend='python',
        notes=['Fresh Python worker per trial; timing starts after module imports.',
               'Solve CPU includes the Lean child process; validation is outside solve timing.',
               'Process wall includes interpreter startup, imports, instrumentation and validation.',
               'The existing 14-worker SRG(36,14,4,6) quest remained active; wall times are load-sensitive.'],
        files_sha256={name:hashlib.sha256((HERE/name).read_bytes()).hexdigest() for name in pilot_files},
        summary=summaries, trials=records)
    output = Path(args.output);output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result, indent=2)+'\n')
    for summary in summaries: print(json.dumps(summary),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true')
    parser.add_argument('--mode', choices=['baseline','lean'])
    parser.add_argument('--quest', type=int, nargs=4)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--output', default=str(HERE/'results/mac-mini.json'))
    args = parser.parse_args()
    if args.worker: worker(args)
    else: main(args)
