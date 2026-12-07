"""Run sequential paired timing trials on the fixed SRG36 pipeline corpus."""
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RESULTS=HERE/'results'


def main():
    env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),SRG_CANON_BACKEND='python',
             OPENBLAS_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',PYTHONHASHSEED='0')
    records=[]
    expected=None
    for trial in range(3):
        for mode in (['python','lean'] if trial%2==0 else ['lean','python']):
            path=RESULTS/f'pipeline-{mode}-{trial+1}.json'
            command=[sys.executable,str(HERE/'measure_rows.py'),'--corpus',str(RESULTS/'pipeline-corpus.json'),
                     '--pipeline','--mode',mode,'--output',str(path)]
            subprocess.run(command,env=env,cwd=ROOT,check=True)
            value=json.loads(path.read_text())
            exact=(value['answers'],value['accepted'])
            if expected is None:expected=exact
            if exact!=expected:raise ValueError('Candidate row or spectral/canonical result mismatch')
            value={k:v for k,v in value.items() if k not in ('answers','accepted')}
            value['trial']=trial+1
            records.append(value)
    summaries=[]
    for mode in ['python','lean']:
        rows=[r for r in records if r['mode']==mode]
        summaries.append(dict(mode=mode,trials=len(rows),inputs=rows[0]['inputs'],candidates=rows[0]['candidates'],
                        median_cpu_sec=statistics.median(r['cpu_sec'] for r in rows),
                        median_wall_sec=statistics.median(r['wall_sec'] for r in rows)))
    result=dict(quest=[36,14,4,6],trials=records,summary=summaries,exact_full_candidate_rows=True,
                exact_spectral_and_canonical_results=True,
                cpu_includes_reaped_lean_child=True,search_completed=False,
                scope='Matched independent partial-matrix expansions through row generation, spectral filtering and canonicalization; not a completed quest or 960-hour run.')
    (RESULTS/'pipeline-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print('SUMMARY:',json.dumps(summaries),flush=True)


if __name__=='__main__':main()
