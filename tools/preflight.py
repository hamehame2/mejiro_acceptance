"""Validate the full TSV without third-party packages. The authoritative Rust engine is NOT run."""
from pathlib import Path
from collections import Counter
import csv, hashlib, re
root=Path(__file__).resolve().parent.parent
src=root/'src'/'rules.rs'
txt=src.read_text(encoding='utf-8')
commands_txt=txt[txt.index('fn command(raw:'):txt.index('pub(crate) fn reserved_stroke')]
commands=set(re.findall(r'^\s*"([^"\n]+)"\s*=>',commands_txt,re.M))
control_keys={'-U','#-','#','#-n'}
full=root/'data'/'inputs.tsv'; uniq=root/'data'/'inputs_unique.tsv'
rows=0; seen={}; conflicts=[]; dup=0; command_rows=[]; category_counts=Counter(); invalid=[]
with full.open(encoding='utf8') as f:
 next(f)
 for line_no,line in enumerate(f,2):
  fields=line.rstrip('\n').split('\t')
  if len(fields)!=4: invalid.append(line_no);continue
  cat,key,value,vowel=fields; rows+=1;category_counts[cat]+=1
  idx=(key,vowel or 'A')
  if idx in seen:
   if seen[idx]!=value:conflicts.append((line_no,key,vowel,seen[idx],value))
   else:dup+=1
  else:seen[idx]=value
  if key in commands or key in control_keys:command_rows.append((cat,key,value,vowel,'command' if key in commands else 'control'))
result=root/'reports'/'source_preflight.csv'
result.parent.mkdir(exist_ok=True)
with result.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['item','value']);
 for k,v in {'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(), 'input_rows':rows,'distinct_stroke_state':len(seen),'duplicates_same_output':dup,'conflicting_expected':len(conflicts),'malformed_lines':len(invalid),'reserved_command_or_control_rows':len(command_rows),'categories':len(category_counts)}.items():w.writerow([k,v])
command_out=root/'reports'/'reserved_input_rows.csv'
with command_out.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['category','stroke','expected','vowel','source_kind']);w.writerows(command_rows)
assert not conflicts and not invalid
assert sum(1 for _ in uniq.open(encoding='utf8'))-1 == len(seen)
print(f'INPUTS={rows} DISTINCT={len(seen)} DUPLICATES={dup} CONFLICTS={len(conflicts)} RESERVED={len(command_rows)} CATEGORIES={len(category_counts)}')
print('Preflight is a format/duplicate check, NOT a Rust translation check')
