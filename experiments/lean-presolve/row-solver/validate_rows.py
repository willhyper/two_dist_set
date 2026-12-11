"""Exact differential checks for the generic Lean next-row backend."""
import argparse
import itertools
import json
from pathlib import Path
import random
import sys
import time

import numpy as np
from srg import canon,database,solver,parallel
from srg.model import PartialSRG,Question
import lean_rows

HERE=Path(__file__).resolve().parent
QUESTS=[(4,2,0,2),(5,2,0,1),(9,4,1,2),(10,6,3,4),(13,6,2,3),
        (16,6,2,2),(16,10,6,6),(21,10,4,5),(28,9,0,4),(50,21,4,12)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE/'results/python-order/validation.json')
    args=parser.parse_args()
    result=dict(random_systems=1000,random_seed=7301,quests=[],target_prefixes=0)
    rng=random.Random(7301)
    server=lean_rows.Server()
    for trial in range(1000):
        n=rng.randrange(7);caps=[rng.randrange(4) for _ in range(n)]
        masks=[rng.randrange(1<<n) for _ in range(rng.randrange(8))]
        rhs=[rng.randrange(10) for _ in masks]
        expected={v for v in itertools.product(*[range(c+1) for c in caps])
                  if all(sum(x for i,x in enumerate(v) if m>>i&1)==b for m,b in zip(masks,rhs))}
        got=server.request(masks,rhs,caps)
        if {tuple(x) for x in got} != expected or len(got)!=len(expected):
            raise ValueError(('random system mismatch',trial))
    try:
        server.request([2],[0],[1])
    except RuntimeError:
        result['protocol_errors_raise_instead_of_pruning']=True
    else:
        raise ValueError('Malformed request did not raise')
    server.close()
    for quest in QUESTS:
        expected={canon.canonical_matrix(m).tobytes() for m in database.get_solutions(*quest)}
        modes=[]
        baseline_sequence=None
        for mode in ['python','lean']:
            if mode=='lean':lean_rows.install()
            started=time.perf_counter()
            found=list(solver.solve(PartialSRG(solver._seed(*quest)),max_solutions=None))
            if mode=='lean':lean_rows.uninstall()
            for m in found:
                if not PartialSRG(m).solved():raise ValueError('invalid graph')
            actual={canon.canonical_matrix(m).tobytes() for m in found}
            if actual!=expected or len(found)!=len(actual):raise ValueError(('graph set mismatch',quest,mode))
            sequence=[m.tobytes() for m in found]
            if baseline_sequence is None:baseline_sequence=sequence
            elif sequence!=baseline_sequence:raise ValueError(('complete graph order mismatch',quest))
            modes.append(dict(mode=mode,solutions=len(found),exact=True,wall_sec=time.perf_counter()-started))
        result['quests'].append(dict(quest=quest,modes=modes))
        print('Exact full graph sets:',quest,len(expected),flush=True)
    # Every target matrix saved by the stopped restart, not merely a count.
    saved=HERE/'results/target-solutions.json'
    targets=[np.array([[int(c) for c in row] for row in rows],dtype=np.int8)
             for rows in json.loads(saved.read_text())]
    for m in targets:
        if not PartialSRG(m).solved():raise ValueError('invalid harvested target graph')
        for rows in range(2,len(m)):
            q=Question.from_matrix(m[:rows])
            # Exact equality of all next-row representatives, not just preservation of one known row.
            py=[a.tobytes() for a in solver.solve_question(q)]
            q=Question.from_matrix(m[:rows])
            lean=[a.tobytes() for a in lean_rows.solve_question(q)]
            if py!=lean:raise ValueError(('target prefix mismatch',rows))
            if m[rows,rows+1:].tobytes() not in lean:
                raise ValueError(('known target continuation lost',rows))
            result['target_prefixes']+=1
    lean_rows.close()
    # Verify the pickle-safe adapter in macOS spawn workers.
    lean_rows.install()
    found=list(parallel.solve_parallel(PartialSRG(solver._seed(13,6,2,3)),max_solutions=None,workers=2))
    lean_rows.uninstall()
    if {canon.canonical_matrix(m).tobytes() for m in found}!={canon.canonical_matrix(m).tobytes() for m in database.get_solutions(13,6,2,3)}:
        raise ValueError('parallel result mismatch')
    result['parallel_spawn_control']=dict(workers=2,solutions=len(found),exact=True,
        reported_worker_cpu_including_lean_sec=parallel.worker_cpu_seconds)
    result['exact_candidate_and_serial_solution_order']=True
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print('All checks passed; target prefixes:',result['target_prefixes'],flush=True)


if __name__=='__main__':main()
