"""Matched real-row corpus, exact candidate comparisons, and paired CPU/wall measurements."""
import argparse
from collections import Counter
import json
from pathlib import Path
import resource
import sys
import time

import numpy as np

from srg import solver, spectral, canon
from srg.model import PartialSRG
import lean_rows

HERE=Path(__file__).resolve().parent


def matrix(rows):
    return np.array([[int(c) for c in row] for row in rows],dtype=np.int8)


def collect(path, count):
    saved=[]
    original=solver.advance
    class Enough(Exception): pass
    def advance(partial):
        if len(saved)>=count: raise Enough
        saved.append([''.join(map(str,row)) for row in partial._matrix.tolist()])
        return original(partial)
    solver.advance=advance
    try:
        list(solver.solve(PartialSRG(solver._seed(36,14,4,6)),max_solutions=None))
    except Enough:
        pass
    finally:
        solver.advance=original
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(saved)+'\n')
    print(json.dumps(dict(corpus_rows=len(saved),by_depth=dict(Counter(map(len,saved))))),flush=True)


def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time()+r.ru_utime+r.ru_stime


def measure(path,mode,output,pipeline=False,limit=None):
    inputs=[PartialSRG(matrix(rows)) for rows in json.loads(path.read_text())[:limit]]
    if mode=='lean':lean_rows.install()
    before,cpu_before=time.perf_counter(),cpu()
    answers=[]
    accepted=[]
    spectrum=spectral.Spectrum(36,14,4,6)
    for partial in inputs:
        group=solver.advance(partial)
        answers.append(group)
        if pipeline:
            kept=[]
            for child in group:
                if child.solved() or spectral.feasible(child._matrix,spectrum):
                    # Include the unchanged canonicalizer's actual cost too.
                    key=canon.canonical_key(child._matrix)
                    kept.append((child._matrix[-1].tobytes().hex(),key.hex() if key is not None else None))
            accepted.append(sorted(kept))
    if mode=='lean':lean_rows.uninstall()
    record=dict(mode=mode,pipeline=pipeline,inputs=len(inputs),cpu_sec=cpu()-cpu_before,wall_sec=time.perf_counter()-before,
                candidates=sum(map(len,answers)),
                answer_order=[[child._matrix[-1].tobytes().hex() for child in group] for group in answers],
                answers=[sorted(child._matrix[-1].tobytes().hex() for child in group) for group in answers])
    if pipeline:record['accepted']=accepted
    # Completeness is checked by comparing full row sets, not these counts.
    for partial,group in zip(inputs,answers):
        if len(group)!=len({child._matrix[-1].tobytes() for child in group}):
            raise ValueError('duplicate candidate rows')
        for child in group:
            row=child._matrix[-1]
            if np.any((row!=0)&(row!=1)) or row[len(partial._matrix)]!=0:
                raise ValueError('bad candidate row')
    output.write_text(json.dumps(record)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k not in ('answers','accepted','answer_order')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus',type=Path,default=HERE/'results/target-corpus.json')
    parser.add_argument('--collect',type=int)
    parser.add_argument('--mode',choices=['python','lean'])
    parser.add_argument('--output',type=Path)
    parser.add_argument('--pipeline',action='store_true')
    parser.add_argument('--limit',type=int)
    args=parser.parse_args()
    if args.collect:collect(args.corpus,args.collect)
    else:measure(args.corpus,args.mode,args.output,args.pipeline,args.limit)
