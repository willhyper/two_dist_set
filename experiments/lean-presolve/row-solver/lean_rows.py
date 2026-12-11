"""Opt-in generic Lean backend for the existing SRG next-row constraints.

No quest-specific constants or whole-quest rejection. One persistent native
Lean process per Python process; protocol errors raise rather than prune.
"""
import atexit
import json
import os
from pathlib import Path
import subprocess
import resource
import time

import numpy as np

_SERVER = None
_ORIGINAL = None
_ORIGINAL_WORK = None


class Server:
    def __init__(self, executable=None):
        self.pid = os.getpid()
        executable = executable or os.environ.get('SRG_LEAN_ROWS') or Path(__file__).parent/'.lake/build/bin/srg_rows'
        self.process = subprocess.Popen([str(executable)], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, text=True, bufsize=1)

    def request(self, masks, rhs, caps):
        self.process.stdin.write(json.dumps(dict(masks=masks, rhs=rhs, caps=caps), separators=(',', ':'))+'\n')
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError('Lean row server exited without a response')
        answer = json.loads(line)
        if not isinstance(answer, list):
            raise RuntimeError('Lean row protocol error: '+repr(answer))
        return answer

    def close(self):
        if self.process.stdin and not self.process.stdin.closed:
            self.process.stdin.close()
        self.process.wait(timeout=10)
        if self.process.returncode != 0:
            raise RuntimeError('Lean row server failed: '+str(self.process.returncode))


def close():
    global _SERVER
    if _SERVER is not None:
        server, _SERVER = _SERVER, None
        server.close()


def server():
    global _SERVER
    if _SERVER is None or _SERVER.pid != os.getpid():
        _SERVER = Server()
    return _SERVER


def _python_order(question, answers):
    """Replay Python's branch priorities only on solution-bearing paths.

    Lean has already found the complete answer set. Do not re-enumerate empty
    branches: partition those answers using the original propagator/fork choice.
    Reversing native output alone cannot preserve dynamic variable priorities.
    """
    if len(answers) <= 1:
        return answers
    from srg import solver, propagate
    from srg.model import NoSolution
    question = question.copy()
    try:
        propagate.run(question)
    except NoSolution as error:
        raise RuntimeError('Python propagation contradicts Lean answers') from error
    if not question.answer.unknown:
        raise RuntimeError('Multiple Lean answers for a fully determined Python question')
    position = int(np.argmin(question.bounds))
    answer_location = int(question.answer.unknown_loc[position])
    start = int(question.answer._loc[answer_location])
    end = start + int(question.answer.quota[answer_location])
    groups = {}
    for answer in answers:
        value = int(answer[start:end].sum())
        groups.setdefault(value, []).append(answer)
    ordered = []
    # fork_enum yields ascending values; solve_question's LIFO stack reverses them.
    for child in reversed(list(solver.fork_enum(question))):
        value = int(child.answer._v[answer_location])
        matching = groups.pop(value, [])
        if matching:
            ordered.extend(_python_order(child, matching))
    if groups:
        raise RuntimeError('Lean answers do not fit the original Python fork tree')
    return ordered


def solve_question(question):
    """Exactly enumerate bounded column counts and expand class representatives."""
    if np.any(question.answer._v != -1) or np.any(question.bounds != 1):
        raise ValueError('Lean adapter requires an unpropagated next-row Question')
    rows, columns = question.A.shape
    groups, by_column = [], {}
    for col in range(columns):
        key = question.A[:, col].tobytes()
        if key not in by_column:
            by_column[key] = len(groups)
            groups.append([])
        groups[by_column[key]].append(col)
    masks = [sum(int(question.A[row, group[0]]) << i for i, group in enumerate(groups))
             for row in range(rows)]
    rhs = list(map(int, question.b))
    caps = list(map(len, groups))
    full_mask = (1 << len(groups))-1
    if not any(mask == full_mask and b == int(question.quota) for mask, b in zip(masks, rhs)):
        masks.append(full_mask)
        rhs.append(int(question.quota))
    answers = []
    for values in server().request(masks, rhs, caps):
        if len(values) != len(groups):
            raise RuntimeError('Lean row response has wrong dimensions')
        answer = np.zeros(columns, dtype=np.int8)
        for group, value in zip(groups, values):
            if not isinstance(value, int) or not 0 <= value <= len(group):
                raise RuntimeError('Lean row response exceeds capacity')
            answer[group[:value]] = 1
        # Fail closed on incorrect output; never quietly treat bridge failure as no rows.
        if not np.array_equal(question.A @ answer, question.b):
            raise RuntimeError('Lean row response violates input equations')
        answers.append(answer)
    yield from _python_order(question, answers)


def work(task):
    # One server per slice, reused for all rows. Reaping it at the slice boundary
    # makes the existing parallel CPU counter include the native Lean child.
    started = time.process_time()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    install()
    try:
        solutions, leftover, explored, _ = _ORIGINAL_WORK(task)
    finally:
        close()
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    child_cpu = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
    return solutions, leftover, explored, time.process_time()-started+child_cpu


def install():
    global _ORIGINAL, _ORIGINAL_WORK
    from srg import solver, parallel
    if _ORIGINAL is None:
        _ORIGINAL = solver.solve_question
        _ORIGINAL_WORK = parallel.work
        solver.solve_question = solve_question
        parallel.work = work


def uninstall():
    global _ORIGINAL, _ORIGINAL_WORK
    from srg import solver, parallel
    if _ORIGINAL is not None:
        solver.solve_question = _ORIGINAL
        parallel.work = _ORIGINAL_WORK
        _ORIGINAL = _ORIGINAL_WORK = None
    close()


atexit.register(close)
