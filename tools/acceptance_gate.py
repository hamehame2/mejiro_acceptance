"""Strict, source-indexed acceptance gate for the actual Rust-generated reports.
Never treats a row count as proof of coverage, and never generates PASS without reports.
"""
import csv, sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
if len(sys.argv) != 4:
    raise SystemExit('Usage: python tools/acceptance_gate.py results.csv command_results.csv session_results.csv')
inputs = [Path(x) for x in sys.argv[1:]]

def read(path, delimiter=','):
    with path.open(encoding='utf-8-sig', newline='') as f:
        if delimiter == '\t':
            # These TSV files are plain-tab separated, NOT CSV-quoted: a literal double-quote
            # is a valid Mejiro output. csv.DictReader would swallow thousands of rows.
            header=f.readline().rstrip('\r\n').split('\t')
            values=[]
            for line_no,line in enumerate(f,2):
                fields=line.rstrip('\r\n').split('\t')
                if len(fields)!=len(header): raise ValueError(f'{path}:{line_no} invalid field count')
                values.append(dict(zip(header,fields)))
            return values
        rd = csv.DictReader(f)
        if not rd.fieldnames: raise ValueError(f'No CSV header: {path}')
        return list(rd)

try:
    truth = read(ROOT/'data'/'inputs_unique.tsv', '\t')
    reserved_truth = read(ROOT/'data'/'reserved_expected.tsv', '\t')
    session_truth = read(ROOT/'data'/'postfix_official.tsv', '\t')
    results, commands, sessions = [read(p) for p in inputs]
except (OSError, ValueError, csv.Error) as e:
    print('MISSING_OR_BROKEN_REPORT:',e,file=sys.stderr)
    raise SystemExit(2)

def identity(r): return (r.get('stroke',''), r.get('previous_vowel','') or 'A')
def expected_identity(r): return (r.get('stroke',''), r.get('previous_vowel','') or 'A')

def compare_exact_keys(expected, actual, key):
    ex=Counter(key(r) for r in expected)
    ac=Counter(key(r) for r in actual)
    missing=list((ex-ac).elements())
    extra=list((ac-ex).elements())
    return not missing and not extra,missing,extra

checks=[]
def check(name, passed, expected, actual, explanation=''):
    checks.append([name,expected,actual,'PASS' if passed else 'FAIL',explanation])

# Match every full input condition, not merely totals; confirm expected text wasn't changed in the Rust result.
key=lambda r:(r.get('stroke',''),r.get('previous_vowel','') or 'A')
coverage, missing, extra = compare_exact_keys(truth,results,key)
check('single_input_exact_coverage',coverage,len(truth),len(results),f'missing={len(missing)} extra={len(extra)} samples={missing[:3]} {extra[:3]}')
truth_by={key(r):r for r in truth}
text_injected=[]; category_injected=[]
for r in results:
    exp=truth_by.get(key(r))
    if exp is not None:
        if r.get('expected')!=exp.get('expected'):text_injected.append((key(r),r.get('expected'),exp.get('expected')))
        if r.get('category')!=exp.get('category'):category_injected.append(key(r))
check('single_expected_text_integrity',not text_injected,0,len(text_injected),repr(text_injected[:3]))
check('single_category_integrity',not category_injected,0,len(category_injected),repr(category_injected[:3]))

reserved_strokes={r['stroke'] for r in reserved_truth}
is_reserved=lambda r:r.get('stroke','') in reserved_strokes
# These are engine-generated key operations represented in the HTML's 記号 category,
# NOT text. The separate command test only covers the 52 explicitly reserved keys.
inline_key_strokes={'-n','n-','n-n'}
is_inline_key=lambda r:r.get('category')=='記号' and r.get('stroke') in inline_key_strokes
textual=[r for r in results if not is_reserved(r) and not is_inline_key(r)]
reserved=[r for r in results if is_reserved(r)]
inline_keys=[r for r in results if is_inline_key(r)]
source_text=[r for r in truth if not is_reserved(r) and not is_inline_key(r)]
source_reserved=[r for r in truth if is_reserved(r)]
source_inline=[r for r in truth if is_inline_key(r)]
check('single_text_status',len(textual)==len(source_text) and all(r.get('status') in ('MATCH_BOTH','MATCH_RUNTIME_ONLY') and r.get('actual_runtime')==r.get('expected') and (r.get('status')!='MATCH_BOTH' or r.get('actual_procedural')==r.get('expected')) and r.get('runtime_operations')=='0' for r in textual),len(source_text),len(textual),repr(dict(Counter(r.get('status') for r in textual))))
check('reserved_separate_from_text',len(reserved)==len(source_reserved),len(source_reserved),len(reserved),repr(dict(Counter(r.get('status') for r in reserved))))
check('inline_key_operations',len(inline_keys)==len(source_inline)==3 and all(r.get('status')=='RUNTIME_KEY_OR_CONTROL' and r.get('runtime_operations')=='1' and r.get('actual_runtime')=='' and 'runtime_request=Ok(Output)' in r.get('notes','') for r in inline_keys),3,len(inline_keys),repr([(r.get('stroke'),r.get('status'),r.get('runtime_operations')) for r in inline_keys]))

cmd_key=lambda r:r.get('stroke','')
cmd_coverage,missing,extra=compare_exact_keys(reserved_truth,commands,cmd_key)
check('command_exact_coverage',cmd_coverage,len(reserved_truth),len(commands),f'missing={len(missing)} extra={len(extra)}')
cmd_by={r['stroke']:r for r in reserved_truth}
cmd_bad=[]
for r in commands:
    source=cmd_by.get(r.get('stroke'))
    if source and (r.get('expected_text')!=source.get('expected_runtime_text') or
                   r.get('expected_request')!=source.get('expected_request') or
                   r.get('expected_keys')!='|'.join(k for k in (source.get('key1'),source.get('key2')) if k and k!='None')):
        cmd_bad.append(r.get('stroke'))
check('command_expected_integrity',not cmd_bad,0,len(cmd_bad),repr(cmd_bad[:3]))
check('command_semantics',len(commands)==len(reserved_truth) and all(r.get('status')=='MATCH' and r.get('actual_text')==r.get('expected_text') and r.get('actual_request')==r.get('expected_request') and r.get('actual_keys')==r.get('expected_keys') for r in commands),len(reserved_truth),len(commands),repr(dict(Counter(r.get('status') for r in commands))))

session_key=lambda r:r.get('stroke_sequence','')
session_cov,missing,extra=compare_exact_keys(session_truth,sessions,session_key)
check('postfix_exact_coverage',session_cov,len(session_truth),len(sessions),f'missing={len(missing)} extra={len(extra)}')
sess_by={r['stroke_sequence']:r['expected_final_output'] for r in session_truth}
session_bad=[r.get('stroke_sequence') for r in sessions if r.get('expected')!=sess_by.get(r.get('stroke_sequence'))]
check('postfix_expected_integrity',not session_bad,0,len(session_bad),repr(session_bad[:3]))
check('postfix_outputs',len(sessions)==len(session_truth) and all(r.get('status')=='MATCH' and r.get('actual')==r.get('expected') for r in sessions),len(session_truth),len(sessions),repr(dict(Counter(r.get('status') for r in sessions))))

p=inputs[0].parent/'acceptance_gates.csv'
with p.open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.writer(f);wr.writerow(['gate','expected','actual','result','details']);wr.writerows(checks)
for name,expected,actual,result,explanation in checks:
    print(f'{result:<4} {name:<32} {actual}/{expected} {explanation[:135]}')
print('TOTAL:',sum(x[3]=='PASS' for x in checks),'/',len(checks),'passed')
raise SystemExit(0 if all(x[3]=='PASS' for x in checks) else 1)
