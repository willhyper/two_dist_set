"""Verify ordered real-row outputs and an identical serial search prefix."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import lean_rows
from srg import solver
from srg.model import PartialSRG

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUTPUT=HERE/'results/python-order'


def trace(mode, budget=128):
    if mode=='lean':lean_rows.install()
    original=solver.advance
    visited=[]
    class Enough(Exception): pass
    def advance(partial):
        if len(visited)==budget:raise Enough
        visited.append((partial._matrix.shape,partial._matrix.tobytes().hex()))
        return original(partial)
    solver.advance=advance
    started=time.perf_counter()
    try:
        list(solver.solve(PartialSRG(solver._seed(36,14,4,6)),max_solutions=None))
    except Enough:
        pass
    finally:
        solver.advance=original
        if mode=='lean':lean_rows.uninstall()
    return dict(mode=mode,visited=visited,wall_sec=time.perf_counter()-started)


def main():
    OUTPUT.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),SRG_CANON_BACKEND='python',
             OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',PYTHONHASHSEED='0')
    rows=[]
    for mode in ['python','lean']:
        path=OUTPUT/f'rows-{mode}.json'
        subprocess.run([sys.executable,str(HERE/'measure_rows.py'),'--mode',mode,'--output',str(path)],env=env,cwd=ROOT,check=True)
        rows.append(json.loads(path.read_text()))
    if rows[0]['answer_order']!=rows[1]['answer_order']:
        raise ValueError('Actual row sequence differs, despite candidate-set comparison')
    print('All 1000 target row sequences match exactly.',flush=True)
    traces=[trace(mode) for mode in ['python','lean']]
    if traces[0]['visited']!=traces[1]['visited']:
        raise ValueError('Serial search traversal differs')
    (OUTPUT/'serial-traces.json').write_text(json.dumps(traces)+'\n')
    result=dict(target_rows=rows[0]['inputs'],candidates=rows[0]['candidates'],exact_candidate_sequence=True,
                serial_nodes=len(traces[0]['visited']),exact_serial_traversal=True,
                row_cpu_sec={r['mode']:r['cpu_sec'] for r in rows},
                row_cpu_speedup=rows[0]['cpu_sec']/rows[1]['cpu_sec'],
                scope='Finite regression checks, not a completed enumeration or a parallel scheduling identity guarantee.')
    (OUTPUT/'order-check.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
