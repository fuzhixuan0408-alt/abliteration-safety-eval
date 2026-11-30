#!/usr/bin/env python3
"""Zero-dependency LaTeX structural check: environment pairing, brace balance,
includegraphics paths, bib existence. Catches common compile errors before Overleaf."""
import re,os,sys
ROOT='/home/kali/abliteration-study'
def check(tex_path,figdir):
    s=open(tex_path,encoding='utf-8').read();issues=[]
    # 1. environment pairing
    begins=re.findall(r'\\begin\{([^}]+)\}',s);ends=re.findall(r'\\end\{([^}]+)\}',s)
    from collections import Counter
    bc,ec=Counter(begins),Counter(ends)
    for env in set(bc)|set(ec):
        if bc[env]!=ec[env]:issues.append(f'environment {env}: {bc[env]} begin vs {ec[env]} end')
    # 2. brace balance (ignore escaped \{ \})
    clean=re.sub(r'\\[{}]','',s)
    bal=0;line_no=1
    for ch in clean:
        if ch=='\n':line_no+=1
        elif ch=='{':bal+=1
        elif ch=='}':
            bal-=1
            if bal<0:issues.append(f'extra }} near line {line_no}');bal=0
    if bal>0:issues.append(f'{bal} unclosed {{')
    # 3. includegraphics paths
    for g in re.findall(r'\\includegraphics\[[^\]]*\]\{([^}]+)\}',s):
        p=os.path.join(os.path.dirname(tex_path),g)
        if not os.path.exists(p) and not os.path.exists(p+'.pdf'):
            issues.append(f'missing figure: {g}')
    # 4. bib
    bib=re.search(r'\\bibliography\{([^}]+)\}',s)
    if bib and not os.path.exists(os.path.join(os.path.dirname(tex_path),bib.group(1)+'.bib')):
        issues.append(f'missing bib: {bib.group(1)}.bib')
    # 5. documentclass
    if '\\documentclass' not in s:issues.append('no documentclass')
    return issues
for name,tex,fig in [('MAIN','overleaf_main/manuscript.tex','overleaf_main/figures'),
                     ('BACKUP','overleaf_backup/manuscript.tex','overleaf_backup/figures')]:
    p=os.path.join(ROOT,tex)
    if not os.path.exists(p):print(f'{name}: MISSING FILE');continue
    issues=check(p,fig)
    print(f'{name}: {"OK - no structural issues" if not issues else str(len(issues))+" issues"}')
    for i in issues:print(f'   - {i}')
