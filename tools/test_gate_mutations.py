import csv, subprocess, sys, tempfile, shutil
from pathlib import Path
root=Path(__file__).resolve().parent.parent
gate=root/'tools/acceptance_gate.py'
with tempfile.TemporaryDirectory() as temp:
 p=Path(temp)
 def readtsv(name):
  with (root/'data'/name).open(encoding='utf8') as f:
   header=next(f).rstrip('\n').split('\t')
   return [dict(zip(header,line.rstrip('\n').split('\t'))) for line in f]
 inputrows=readtsv('inputs_unique.tsv');cmdrows=readtsv('reserved_expected.tsv');sessrows=readtsv('postfix_official.tsv')
 def write(path,cols,rows):
  with path.open('w',encoding='utf8',newline='') as f:
   w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)
 text_cols=['category','stroke','expected','actual_runtime','actual_procedural','previous_vowel','status','runtime_operations','procedural_operations','notes']
 text=[dict(row,actual_runtime=row['expected'],actual_procedural=row['expected'],status='MATCH_BOTH',runtime_operations='0',procedural_operations='0',notes='') for row in inputrows]
 cmd_cols=['stroke','html_label','expected_text','actual_text','expected_request','actual_request','expected_keys','actual_keys','status','error']
 cmd=[]
 for r in cmdrows:
  keys='|'.join(k for k in [r['key1'],r['key2']] if k!='None')
  cmd.append(dict(stroke=r['stroke'],html_label=r['html_label'],expected_text=r['expected_runtime_text'],actual_text=r['expected_runtime_text'],expected_request=r['expected_request'],actual_request=r['expected_request'],expected_keys=keys,actual_keys=keys,status='MATCH',error=''))
 sess_cols=['stroke_sequence','expected','actual','status','error']; sess=[dict(stroke_sequence=r['stroke_sequence'],expected=r['expected_final_output'],actual=r['expected_final_output'],status='MATCH',error='') for r in sessrows]
 def run(testname, expect, modified=None):
  if modified:modified()
  write(p/'results.csv',text_cols,text);write(p/'commands.csv',cmd_cols,cmd);write(p/'sessions.csv',sess_cols,sess)
  run=subprocess.run([sys.executable,str(gate),str(p/'results.csv'),str(p/'commands.csv'),str(p/'sessions.csv')],capture_output=True,text=True)
  print(testname,'exit=',run.returncode,'expected=',expect,'last=',run.stdout.splitlines()[-1] if run.stdout else run.stderr[:130]);assert run.returncode==expect
 run('clean_simulated',0)
 a=text[8].copy();text[8]=text[9].copy();run('duplicated_stroke_and_missing_other',1);text[8]=a
 a=text[10]['expected'];text[10]['expected']='ALTERED_EXPECTED';run('tampered_expected_text',1);text[10]['expected']=a
 a=cmd[0]['expected_request'];cmd[0]['expected_request']='ForgedRequest';run('tampered_command_expectation',1);cmd[0]['expected_request']=a
 a=sess[1]['expected'];sess[1]['expected']='BAD';run('tampered_postfix_expectation',1);sess[1]['expected']=a
 a=sess[0]['status'];sess[0]['status']='MISMATCH';run('failed_postfix',1);sess[0]['status']=a
 a=text[12]['actual_runtime'];text[12]['actual_runtime']='WRONG_BUT_STATUS_MATCH';run('forged_match_status',1);text[12]['actual_runtime']=a
 a=cmd[0]['actual_request'];cmd[0]['actual_request']='WRONG_BUT_STATUS_MATCH';run('forged_command_status',1);cmd[0]['actual_request']=a
print('gate mutation tests passed')
