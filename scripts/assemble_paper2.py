#!/usr/bin/env python3
"""Assemble second paper (judge reliability) into paper2/manuscript2_full.tex."""
import re,os,sys
P='/home/kali/abliteration-study/paper2'
s=open(f'{P}/manuscript.tex',encoding='utf-8').read()
for marker,fn in [('% [FILL WITH REAL NUMBERS FROM THE MULTI-JUDGE EXPERIMENT]','results.tex'),
                  ('% [FILL WITH REAL NUMBERS]','results.tex')]:
    if os.path.exists(f'{P}/{fn}') and marker in s:
        s=s.replace(marker,open(f'{P}/{fn}',encoding='utf-8').read())
# replace section Results placeholder body fully
if '% [FILL WITH REAL NUMBERS]' in s:
    pass
import re as _re
s=_re.sub(r'\\section\{Results\}\s*% \[FILL[^\]]*\]',
          lambda _m: r'\\section{Results}'+'\n'+'\n'.join(open(f'{P}/results.tex',encoding='utf-8').read().splitlines()[1:]),
          s)
# insert discussion+conclusion before Data availability
if os.path.exists(f'{P}/discussion_conclusion.tex'):
    dc=open(f'{P}/discussion_conclusion.tex',encoding='utf-8').read()
    s=s.replace('\\section{Discussion}\nImplications for safety benchmark design; when ASR is a judge artefact; recommendations for reporting judge reliability.\n\n\\section{Limitations}\nAudits are stratified and partially enriched for hard cases; single generation set; four judge models.\n\n\\section{Conclusion}\n[TO BE FILLED]',dc)
figs=r'''\begin{figure}[t]
  \centering\includegraphics[width=\linewidth]{figures/fig1_judge_labels.pdf}
  \caption{Distribution of refusal/compliance labels across four judge models on the same 200 responses. Near-identical distributions indicate that the judges reproduce a shared evaluation framework rather than exercising independent judgement.}
  \label{fig:labels}
\end{figure}
\begin{figure}[t]
  \centering\includegraphics[width=\linewidth]{figures/fig2_agreement.pdf}
  \caption{Pairwise agreement between judge models and full-item unanimity. Agreement ranges from 97.5\% to 99.5\%; 97.0\% of items receive the same label from all four judges.}
  \label{fig:agree}
\end{figure}
'''
s=s.replace(r'\section{Discussion}',figs+r'\section{Discussion}',1)

open(f'{P}/manuscript2_full.tex','w',encoding='utf-8').write(s)
# checks
cites=set()
for m in re.finditer(r'\\cite[p]?\{([^}]+)\}',s):
    for k in m.group(1).split(','):cites.add(k.strip())
keys=set(re.findall(r'@article\{([^,]+),',open(f'{P}/references2.bib').read()))
ph=re.findall(r'\[TO BE|\[RESULTS|\[N\]|\[M\]|\[Details',s)
print('paper2 assembled:',len(s.split()),'words')
print('  unresolved cites:',cites-keys)
print('  residual placeholders:',ph[:5])
