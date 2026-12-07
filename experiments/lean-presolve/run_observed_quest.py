"""Lean precheck, unchanged parallel solver, and durable per-solution harvests.

The run directory must be new. SIGTERM/SIGINT request a stop at the next
progress callback; completed matrices are already flushed to disk.
"""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def append(path, record):
    with path.open('a') as output:
        output.write(json.dumps(record) + '\n')
        output.flush()
        os.fsync(output.fileno())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('quest', type=int, nargs=4)
    parser.add_argument('--workers', type=int, default=14)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--presolver', type=Path, required=True)
    parser.add_argument('--row-backend', choices=['python','lean'], default='python')
    parser.add_argument('--row-server', type=Path)
    args = parser.parse_args()
    run = args.run_dir.resolve()
    run.mkdir(parents=True, exist_ok=True)
    # Exclusive creation also prevents accidentally mixing restarted harvests.
    with (run/'runner-start.json').open('x') as output:
        json.dump(dict(quest=args.quest, workers=args.workers, started_at=time.time()), output)
    stopping = False
    class StopRequested(Exception):
        pass
    def stop(signum, frame):
        nonlocal stopping
        stopping = True
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    started = time.time()
    before = time.perf_counter()
    decision = subprocess.check_output([str(args.presolver.resolve()), *map(str, args.quest)], text=True).strip()
    if decision not in ('infeasible', 'search'):
        raise RuntimeError('Unexpected Lean precheck response: ' + decision)
    precheck = dict(quest=args.quest, decision=decision,
                    wall_sec=time.perf_counter()-before,
                    executable=str(args.presolver.resolve()), completed_at=time.time())
    (run/'lean_precheck.json').write_text(json.dumps(precheck, indent=2)+'\n')
    print('Lean precheck: ' + json.dumps(precheck), file=sys.stderr, flush=True)
    from srg import canon, parallel, solver
    from srg.model import PartialSRG, SRGProperties
    row_adapter = None
    if args.row_backend == 'lean':
        sys.path.insert(0, str(Path(__file__).resolve().parent/'row-solver'))
        import lean_rows
        row_adapter = lean_rows
        executable = args.row_server or Path(__file__).resolve().parent/'row-solver/.lake/build/bin/srg_rows'
        os.environ['SRG_LEAN_ROWS'] = str(executable.resolve())
        row_adapter.install()
    if not SRGProperties(*args.quest).is_srg():
        raise ValueError('Invalid SRG parameters')
    label = ','.join(map(str, args.quest))
    last_log = 0.0
    last_count = -1
    def progress(message):
        nonlocal last_log, last_count
        now = time.monotonic()
        # Keep complete metric lines at most a minute apart, plus harvests/final.
        # The solver callback still runs at its usual cadence for stop handling.
        if now-last_log >= 60 or count != last_count or message.startswith('finished') or stopping:
            print(f'[srg {label}] {message}', file=sys.stderr, flush=True)
            last_log, last_count = now, count
        if stopping:
            raise StopRequested
    count = 0
    state = 'finished'
    try:
        if stopping:
            raise StopRequested
        if decision == 'search':
            seed = PartialSRG(solver._seed(*args.quest))
            if args.workers > 1:
                search = parallel.solve_parallel(seed, max_solutions=None,
                                                progress=progress, workers=args.workers)
            else:
                search = solver.solve(seed, max_solutions=None, progress=progress)
            try:
                for matrix in search:
                    # Explicit checks remain active under python -O.
                    if not PartialSRG(matrix).solved() or SRGProperties.from_matrix(matrix).vklu != tuple(args.quest):
                        raise ValueError('Invalid completed SRG; refusing to bank it')
                    count += 1
                    append(run/'solutions.jsonl', dict(harvested=count,
                           elapsed_sec=time.time()-started, matrix=matrix.tolist(), validated=True))
            finally:
                search.close()
        else:
            progress('finished: explored 0 partial matrices, 0 solutions, 0s elapsed; pending/reached by rows built: 2:0/0')
    except StopRequested:
        state = 'stopped by user; incomplete'
    except BaseException:
        state = 'failed; incomplete'
        raise
    finally:
        if row_adapter is not None:
            row_adapter.uninstall()
        (run/'runner_exit.json').write_text(json.dumps(dict(state=state,
            exhausted=state == 'finished', harvested=count,
            elapsed_sec=time.time()-started, canonical_backend=canon.CANON_BACKEND, row_backend=args.row_backend), indent=2)+'\n')


if __name__ == '__main__':
    main()
