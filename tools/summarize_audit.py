"""Summarize output from the Rust audit runner; Python stdlib only."""
import csv, sys
from collections import Counter, defaultdict
from pathlib import Path
if len(sys.argv) != 2:
    raise SystemExit('Usage: python tools/summarize_audit.py reports/results.csv')
p = Path(sys.argv[1]); tally=Counter(); cats=defaultdict(Counter); examples=defaultdict(list)
with p.open(encoding='utf-8', newline='') as fp:
    for row in csv.DictReader(fp):
        status=row['status'];cat=row['category'];tally[status]+=1;cats[cat][status]+=1
        if status not in ('MATCH_BOTH','MATCH_RUNTIME_ONLY') and len(examples[status]) < 20:
            examples[status].append((row['stroke'],row['expected'],row['actual_runtime'],row['actual_procedural'],row['previous_vowel']))
summary=p.parent/'summary.csv'
with summary.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['category','status','count']);
    for c in sorted(cats):
        for s,n in sorted(cats[c].items()):w.writerow([c,s,n])
example_path=p.parent/'needs_review.csv'
with example_path.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['status','stroke','expected','actual_runtime','actual_procedural','previous_vowel']);
    for status, group in examples.items():
        for example in group:w.writerow([status,*example])
print('TOTAL',sum(tally.values()),dict(tally));print('SUMMARY',summary,'SAMPLES',example_path)
