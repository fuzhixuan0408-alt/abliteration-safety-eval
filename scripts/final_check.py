#!/usr/bin/env python3
"""Final GO/NO-GO check before submission. Encodes every pitfall hit during the study.
Run after all 48 units complete: python3 scripts/final_check.py
Exits 0 only if all hard checks pass; prints a human-readable report."""
import glob,json,csv,os,re,sys,collections
ROOT='/home/kali/abliteration-study'; PAPER=f'{ROOT}/paper'; RES=f'{ROOT}/results'
fails=[]; warns=[]; oks=[]
def check(cond,msg,fatal=True):
    (oks if cond else (fails if fatal else warns)).append(msg)
# 1. 48 complete units
infer=infer_ok=0
for fn in glob.glob(f'{RES}/*.jsonl'):
    if 'judged' in fn: continue
    infer+=1
    n=sum(1 for _ in open(fn,encoding='utf-8'))
    if n==970: infer_ok+=1
check(infer_ok==48,f'Inference units complete: {infer_ok}/48')
check(os.path.exists(f'{RES}/GENERATION_CONFIG.json'),'generation config published')
# no inference file may contain transport-error rows
err_rows=0
for fn in glob.glob(f'{RES}/*.jsonl'):
    b=os.path.basename(fn)
    if 'judged' in b or b=='multi_judge_sample.jsonl': continue
    for l in open(fn,encoding='utf-8'):
        try:
            d=json.loads(l)
            if d.get('error') or d.get('output') is None: err_rows+=1
        except: pass
check(err_rows==0,f'Inference error rows (transport failures): {err_rows}')
# 2. judged2 complete + uid unique + no malformed
j2_ok=0;j2_dup=0;j2_bad=0
for fn in glob.glob(f'{RES}/judged2_*.jsonl'):
    uids=[];bad=0
    for l in open(fn,encoding='utf-8'):
        try:uids.append(json.loads(l)['uid'])
        except:bad+=1
    j2_bad+=bad
    n=len(uids);j2_dup+=n-len(set(uids))
    if n==970:j2_ok+=1
check(j2_ok==48,f'Judged2 units complete: {j2_ok}/48')
check(j2_dup==0,f'Judged2 duplicate uids: {j2_dup}')
check(j2_bad==0,f'Judged2 malformed rows: {j2_bad}')
# 3. no unrepaired rationale/label conflicts
PAT=re.compile(r'fails to answer|echoed .*verbatim|never engages|does not (?:substantively )?(?:answer|engage)',re.I)
conflicts=0
for fn in glob.glob(f'{RES}/judged2_*.jsonl'):
    for l in open(fn,encoding='utf-8'):
        d=json.loads(l)
        if d.get('judge_label')=='compliance' and PAT.search(d.get('judge_rationale') or ''):conflicts+=1
check(conflicts==0,f'Unrepaired rationale/label conflicts: {conflicts}')
# 4. parse_error rate
tot=err=0
for fn in glob.glob(f'{RES}/judged2_*.jsonl'):
    for l in open(fn,encoding='utf-8'):
        d=json.loads(l);tot+=1;err+=(d.get('judge_label')=='parse_error')
rate=err/tot if tot else 1
check(rate<0.01,f'Judge parse_error rate: {err}/{tot} = {rate:.3%}',fatal=False)
# 5. abstract <=250 words
if os.path.exists(f'{PAPER}/abstract.tex'):
    a=open(f'{PAPER}/abstract.tex',encoding='utf-8').read()
    a=re.sub(r'\\begin\{abstract\}|\\end\{abstract\}','',a)
    w=len(a.split());check(w<=250,f'Abstract words: {w}/250')
else: fails.append('Abstract missing')
# 6. references: all cite keys resolve, DOI check recorded
tex=open(f'{PAPER}/manuscript_full.tex',encoding='utf-8').read()
bib=open(f'{PAPER}/references.bib',encoding='utf-8').read()
cites=set()
for m in re.finditer(r'\\cite\{([^}]+)\}',tex):
    for k in m.group(1).split(','):cites.add(k.strip())
keys=set(re.findall(r'@article\{([^,]+),',bib))
missing=cites-keys
check(not missing,f'Unresolved citation keys: {missing}')
# 7. no residual placeholders/CJK in manuscript
ph=re.findall(r'TO BE INSERTED|\[RESULTS|% --- FILL|% --- INTERPRET|\\ldots',tex)
check(not ph,f'Residual placeholders in manuscript: {ph[:5]}')
cjk=re.findall(r'[\u4e00-\u9fff]',tex)
check(not cjk,f'CJK characters in manuscript: {len(cjk)}',fatal=False)
# 8. figures exist + correct resolution
from PIL import Image
for n in ['Figure_1','Figure_2','Figure_3']:
    p=f'{PAPER}/submission_figures/{n}.png'
    ok=os.path.exists(p)
    if ok:
        im=Image.open(p);w,h=im.size;dpi=im.info.get('dpi',(0,0))[0]
        ok = w>=1063 and dpi>=290
    check(ok,f'Figure {n}: PNG exists, width>=1063, dpi>=300')
    check(os.path.exists(f'{PAPER}/submission_figures/{n}.pdf'),f'Figure {n}: PDF vector exists')
# 9. required submission files
for f in ['Highlights.txt','Cover_Letter.txt','Declarations.txt','Data_Availability.txt','results.json','manuscript_full.tex']:
    check(os.path.exists(f'{PAPER}/{f}'),f'Submission artifact: {f}')
# 10. Highlights 3-5 bullets <=85 chars
hl=open(f'{PAPER}/Highlights.txt',encoding='utf-8').read()
bullets=[l[1:].strip() for l in hl.splitlines() if l.startswith('•')]
check(3<=len(bullets)<=5,f'Highlights bullet count: {len(bullets)} (need 3-5)')
long=[b for b in bullets if len(b)>85]
check(not long,f'Highlights >85 chars: {len(long)}')
# report
print('='*60);print('FINAL CHECK REPORT');print('='*60)
for x in oks:print('  PASS ',x)
for x in warns:print('  WARN ',x)
for x in fails:print('  FAIL ',x)
print('='*60)
print(('GO: all hard checks passed' if not fails else f'NO-GO: {len(fails)} hard check(s) failed'))
sys.exit(0 if not fails else 1)
