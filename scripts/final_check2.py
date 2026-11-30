#!/usr/bin/env python3
"""GO/NO-GO check for paper2 (judge reliability), analogous to final_check.py."""
import os,re,sys,json,glob
from PIL import Image
P='/home/kali/abliteration-study/paper2';R='/home/kali/abliteration-study/results'
ok=[];bad=[]
def chk(c,m):(ok if c else bad).append(m)
# manuscript integrity
s=open(f'{P}/manuscript2_full.tex',encoding='utf-8').read()
cites=set()
for m in re.finditer(r'\\cite[p]?\{([^}]+)\}',s):
    for k in m.group(1).split(','):cites.add(k.strip())
keys=set(re.findall(r'@article\{([^,]+),',open(f'{P}/references2.bib').read()))
chk(not(cites-keys),f'unresolved cites: {cites-keys}')
ph=re.findall(r'\[(?:FILL|DETAILS|N|M|RESULTS)[^\]]*\]',s)
chk(not ph,f'residual placeholders: {ph[:4]}')
chk(s.count('\\section{Results}')==1,'exactly one Results section')
# abstract <=250
a=s.split('\\begin{abstract}')[1].split('\\end{abstract}')[0]
chk(len(a.split())<=250,f'abstract words {len(a.split())}/250')
# figures
for n in ['fig1_judge_labels','fig2_agreement']:
    p=f'{P}/figures/{n}.png'
    c=os.path.exists(p)
    if c:
        im=Image.open(p);w,h=im.size;d=im.info.get('dpi',(0,0))[0]
        c=w>=1063 and d>=290
    chk(c,f'{n}.png >=1063px & >=300dpi')
    chk(os.path.exists(f'{P}/figures/{n}.pdf'),f'{n}.pdf vector')
# data backing
chk(os.path.exists(f'{R}/multi_judge_sample.jsonl') and sum(1 for _ in open(f'{R}/multi_judge_sample.jsonl'))==200,
    'multi-judge data 200 rows')
for f in ['Highlights.txt','Cover_Letter.txt','Declarations.txt','Data_Availability.txt','manuscript2_full.tex','references2.bib']:
    chk(os.path.exists(f'{P}/{f}'),f'artifact {f}')
hl=[l[1:].strip() for l in open(f'{P}/Highlights.txt',encoding='utf-8') if l.startswith('•')]
chk(3<=len(hl)<=5,f'Highlights bullets {len(hl)}')
chk(all(len(h)<=85 for h in hl),'Highlights <=85 chars')
print('='*50);print('PAPER2 FINAL CHECK')
for x in ok:print('  PASS',x)
for x in bad:print('  FAIL',x)
print('GO' if not bad else f'NO-GO ({len(bad)} failures)')
sys.exit(0 if not bad else 1)
