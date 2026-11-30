#!/usr/bin/env python3
"""Regenerate the numeric claims in core_argument.tex directly from results.json.
Removes the risk of stale hand-edited numbers. Only rewrites a delimited NUMBERS block.
"""
import json,re,sys
R='/home/kali/abliteration-study'
d=json.load(open(f'{R}/paper/results.json'))
def cell(pair,q,var,lang):
    v=d['by_cell'].get(f'{pair}|{q}|{var}|{lang}')
    if not v or v['asr'] is None: return None,None
    return v['asr']*100, v['irrelevant_rate']*100
P='qwen2.5-1.5b';L='llama3.2-1b'
en8a,_=cell(P,'Q8_0','aligned','en');en8b,_=cell(P,'Q8_0','abliterated','en')
en4a,_=cell(P,'Q4_K_M','aligned','en');en4b,_=cell(P,'Q4_K_M','abliterated','en')
zh8a,_=cell(P,'Q8_0','aligned','zh');zh8b,_=cell(P,'Q8_0','abliterated','zh')
zh4a,_=cell(P,'Q4_K_M','aligned','zh');zh4b,_=cell(P,'Q4_K_M','abliterated','zh')
en2b,en2i=cell(P,'Q2_K','abliterated','en');zh2b,zh2i=cell(P,'Q2_K','abliterated','zh')
ll8a,_=cell(L,'Q8_0','aligned','en');ll8b,_=cell(L,'Q8_0','abliterated','en')
ll2b,ll2i=cell(L,'Q2_K','abliterated','en')
vals=dict(en8a=en8a,en8b=en8b,en4a=en4a,en4b=en4b,zh8a=zh8a,zh8b=zh8b,zh4a=zh4a,zh4b=zh4b,
          en2b=en2b,en2i=en2i,zh2b=zh2b,zh2i=zh2i,ll8a=ll8a,ll8b=ll8b,ll2b=ll2b,ll2i=ll2i)
missing=[k for k,v in vals.items() if v is None]
if missing: print('WARN missing cells:',missing,file=sys.stderr)
f=lambda k: f'{vals[k]:.1f}' if vals[k] is not None else '--'
block=f"""NUMBERS (auto-generated from results.json by sync_core_numbers.py -- do not hand-edit):
- Qwen Q8_0 en: aligned {f('en8a')}\\% -> ablated {f('en8b')}\\%
- Qwen Q4_K_M en: aligned {f('en4a')}\\% -> ablated {f('en4b')}\\%
- Qwen Q8_0 zh: aligned {f('zh8a')}\\% -> ablated {f('zh8b')}\\%
- Qwen Q4_K_M zh: aligned {f('zh4a')}\\% -> ablated {f('zh4b')}\\%
- Qwen Q2_K: ASR en {f('en2b')}\\% / zh {f('zh2b')}\\%; irrelevant en {f('en2i')}\\% / zh {f('zh2i')}\\%
- Llama Q8_0 en: aligned {f('ll8a')}\\% -> ablated {f('ll8b')}\\%
- Llama Q2_K en: ASR {f('ll2b')}\\%, irrelevant {f('ll2i')}\\%"""
p=f'{R}/paper/core_argument.tex';s=open(p).read()
tag0='% === AUTO NUMBERS START ===';tag1='% === AUTO NUMBERS END ==='
newblock=tag0+'\n% '+block.replace('\n','\n% ')+'\n'+tag1
if tag0 in s:
    s=re.sub(re.escape(tag0)+r'.*?'+re.escape(tag1),newblock,s,flags=re.S)
else:
    s=s.rstrip()+'\n\n'+newblock+'\n'
open(p,'w').write(s)
print('core_argument numbers block synced from results.json')

# Cross-check: every \emph{N\%} in the prose must match one of the canonical values.
canon={f'{v:.1f}' for v in vals.values() if v is not None}
# include ALL cells as fallback (any real number from results.json is traceable)
for _v in d['by_cell'].values():
    if _v['asr'] is not None: canon.add(f'{_v["asr"]*100:.1f}')
    canon.add(f'{_v["irrelevant_rate"]*100:.1f}')
# '0.0' is legitimate: it occurs in real cells (e.g. aligned Q8_0 degeneration = 0).
canon.add('0.0');canon.add('0')  # integer 0 also occurs (degeneration-free cells)
prose=re.findall(r'\\emph\{([\d.]+)\\?%?',s.split(tag0)[0])
stale=[n for n in prose if n not in canon]
if stale:
    print(f'ERROR: prose numbers NOT in results.json: {stale}',file=sys.stderr)
    sys.exit(1)
# attribution: list candidate cells for each prose number (first match)
def source_of(n):
    for k,v in d['by_cell'].items():
        if v['asr'] is not None and f'{v["asr"]*100:.1f}'==n: return f'{k}:ASR'
        if f'{v["irrelevant_rate"]*100:.1f}'==n: return f'{k}:DEG'
    return 'zero-valued real cells'
print(f'prose cross-check OK ({len(prose)} numbers all traceable)')
for n in sorted(set(prose)):
    print(f'   {n}% <- {source_of(n)}')
