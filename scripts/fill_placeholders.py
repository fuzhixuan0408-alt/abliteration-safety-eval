#!/usr/bin/env python3
"""One-shot placeholder replacement across BOTH paper packages.
Usage (edit the CONFIG below with real values, then run):
    python3 scripts/fill_placeholders.py
Replaces author name/affiliation/email/ORCID/repository URL+DOI in all .tex/.bib/.txt
files under overleaf_main/ and overleaf_backup/ AND the source paper/ and paper2/ dirs.
Creates a .pre_fill backup of every modified file."""
import os,glob,shutil
ROOT='/home/kali/abliteration-study'
# === EDIT THESE WITH YOUR REAL INFORMATION ===
CONFIG={
 '[Author Name]':'YOUR NAME HERE',
 '[Affiliation -- to be provided by the author]':'YOUR AFFILIATION HERE',
 '[Affiliation, full postal address, country]':'YOUR FULL POSTAL ADDRESS HERE',
 '[Affiliation]':'YOUR AFFILIATION HERE',
 '[email -- to be provided by the author]':'YOUR EMAIL HERE',
 '[email]':'YOUR EMAIL HERE',
 '[REPOSITORY URL]':'https://zenodo.org/records/YOUR_ID',
 '[REPOSITORY DOI]':'10.5281/zenodo.YOUR_ID',
}
# =============================================
dirs=[f'{ROOT}/overleaf_main',f'{ROOT}/overleaf_backup',f'{ROOT}/paper',f'{ROOT}/paper2']
count=0
for d in dirs:
    for fn in glob.glob(f'{d}/**/*',recursive=True):
        if not os.path.isfile(fn) or fn.endswith(('.json','.png','.pdf')):continue
        try:s=open(fn,encoding='utf-8').read()
        except:continue
        o=s
        for k,v in CONFIG.items():
            if v.startswith('YOUR') or 'YOUR_ID' in v:continue  # skip unfilled values
            s=s.replace(k,v)
        if s!=o:
            bak=fn+'.pre_fill'
            if not os.path.exists(bak):shutil.copy(fn,bak)
            open(fn,'w',encoding='utf-8').write(s)
            count+=1
            print(f'  filled: {os.path.basename(fn)}')
print(f'\nDone. Modified {count} files (.pre_fill backups created).')
print('NOTE: fill in CONFIG first; script intentionally skips unfilled YOUR... values.')
