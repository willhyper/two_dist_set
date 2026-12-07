"""Compare hourly snapshots with the preserved first-960-hour baseline."""
import csv
import json
from pathlib import Path


def update(run):
    run = Path(run)
    update_milestones(run)
    baseline = {int(row['hour']): row for row in csv.DictReader((run/'baseline-hourly.csv').open())}
    samples = [json.loads(line) for line in (run/'samples.jsonl').read_text().splitlines()]
    comparisons = []
    for sample in samples:
        hour = int(sample['elapsed_sec']//3600)
        if hour not in baseline:
            continue
        old = baseline[hour]
        new = sample.get('dedup') or {}
        row = dict(hour=hour, new_elapsed_sec=sample['elapsed_sec'],
                   baseline_elapsed_sec=old['elapsed_sec'],
                   baseline_harvested=int(old['reported_harvested']), new_harvested=sample['harvested'],
                   baseline_pending=int(old['pending_master_only']), new_pending=sample['total_pending'],
                   baseline_rss_gib=old['rss_gib'], new_rss_gib=sample['rss_gib'],
                   baseline_keys=old['retained_keys'], new_keys=new.get('keys'),
                   baseline_duplicate_hits=old['duplicate_hits_cumulative'], new_duplicate_hits=new.get('duplicate_hits'),
                   baseline_table_bytes=old['table_bytes'], new_table_bytes=new.get('table_bytes'))
        comparisons.append(row)
    if comparisons:
        with (run/'comparison.csv').open('w') as output:
            writer = csv.DictWriter(output, fieldnames=list(comparisons[0]),lineterminator='\n')
            writer.writeheader();writer.writerows(comparisons)
        (run/'comparison-latest.json').write_text(json.dumps(comparisons[-1],indent=2)+'\n')
    return comparisons[-1] if comparisons else None


def update_milestones(run):
    baseline_path = run/'baseline-harvests.jsonl'
    solutions_path = run/'solutions.jsonl'
    if not baseline_path.exists() or not solutions_path.exists():
        return
    baseline = [json.loads(line) for line in baseline_path.read_text().splitlines()]
    # Ignore an incomplete final line while the solver appends a matrix.
    text = solutions_path.read_text()
    complete = text.rsplit('\n', 1)[0] if '\n' in text else ''
    current = [json.loads(line) for line in complete.splitlines() if line]
    rows = []
    for count in [1, 6, 51, 57, 59, 68, 72, 79, 90, 180]:
        old = next((x['elapsed_sec'] for x in baseline if x['harvested'] >= count), None)
        new = next((x['elapsed_sec'] for x in current if x['harvested'] >= count), None)
        rows.append(dict(solutions=count, baseline_reported_sec=old, new_banked_sec=new,
                         elapsed_ratio=old/new if old is not None and new else None))
    with (run/'milestones.csv').open('w') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    (run/'milestones.json').write_text(json.dumps(rows, indent=2)+'\n')


if __name__ == '__main__':
    import sys
    print(json.dumps(update(sys.argv[1])))
