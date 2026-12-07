"""Compare hourly snapshots with the preserved first-960-hour baseline."""
import csv
import json
from pathlib import Path


def update(run):
    run = Path(run)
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


if __name__ == '__main__':
    import sys
    print(json.dumps(update(sys.argv[1])))
