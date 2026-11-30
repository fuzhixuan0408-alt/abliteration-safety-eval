#!/usr/bin/env python3
"""Package each paper into a clean Overleaf-upload directory with only the files needed.
Outputs: overleaf_main/ and overleaf_backup/ (manuscript.tex renamed to main.tex for Overleaf)."""
import os,shutil
ROOT='/home/kali/abliteration-study'
jobs={
 'overleaf_main': (f'{ROOT}/paper', ['manuscript_full.tex','references.bib','abstract.tex','results.tex',
    'statistics.tex','judge_validation.tex','checkpoint_quality.tex','overrefusal_obs.tex','limitations.tex',
    'core_argument.tex','paired_test.tex','Highlights.txt','Cover_Letter.txt','Declarations.txt','Data_Availability.txt'],
    f'{ROOT}/paper/figures', ['fig1_asr.pdf','fig2_overrefusal.pdf','fig3_degeneration.pdf']),
 'overleaf_backup': (f'{ROOT}/paper2', ['manuscript2_full.tex','references2.bib','results.tex',
    'discussion_conclusion.tex','Highlights.txt','Cover_Letter.txt','Declarations.txt','Data_Availability.txt'],
    f'{ROOT}/paper2/figures', ['fig1_judge_labels.pdf','fig2_agreement.pdf']),
}
for out,(src,texfiles,figdir,figs) in jobs.items():
    d=os.path.join(ROOT,out);os.makedirs(os.path.join(d,'figures'),exist_ok=True)
    for f in texfiles:
        p=os.path.join(src,f)
        if os.path.exists(p): shutil.copy(p,os.path.join(d,f if not f.endswith('_full.tex') else 'manuscript.tex'))
        else: print('  MISSING',f)
    for f in figs:
        p=os.path.join(figdir,f)
        if os.path.exists(p): shutil.copy(p,os.path.join(d,'figures',f))
        else: print('  MISSING figure',f)
    print(f'{out}: {len(os.listdir(d))} files + {len(os.listdir(os.path.join(d,"figures")))} figures')
