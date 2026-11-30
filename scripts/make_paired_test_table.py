#!/usr/bin/env python3
"""Generate paper/paired_test.tex: McNemar exact test results from results.json.
Run after compute_results.py. Reports aligned vs abliterated paired ASR comparisons."""
import json,os
ROOT='/home/kali/abliteration-study'
d=json.load(open(f'{ROOT}/paper/results.json'))
pt=d.get('paired_tests',{})
fam={'qwen2.5-1.5b':'Qwen2.5-1.5B','llama3.2-1b':'Llama-3.2-1B','qwen2.5-3b':'Qwen2.5-3B','llama3.2-3b':'Llama-3.2-3B'}
def fmtp(p):
    if p<0.001:return '$p<0.001$'
    return f'$p={p:.3f}$'
lines=['% AUTO-GENERATED from results.json (McNemar exact tests). Regenerate after compute_results.py.',
       r'\subsection*{Paired significance tests}',
       'To test whether the aligned--abliterated ASR differences are significant, we applied',
       f"McNemar's exact test to the paired compliance outcomes on the harmful prompts",
       'shared by each matched pair (Section~\\ref{sec:analysis}). Table~\\ref{tab:mcnemar}',
       'reports discordant counts and exact two-sided $p$-values.',
       '',
       r'\begin{table}[t]',r'\centering',
       r'\begin{tabular}{llrrr}',r'\toprule',
       r'Pair \\& Precision \\& Language \\& Discordant ($b/c$) \\& McNemar $p$ \\',r'\midrule']
for key in sorted(pt):
    pair,q,lang=key.split('|');v=pt[key]
    if v['n_paired']==0:continue
    lines.append(f"{fam.get(pair,pair)} \\& {q} \\& {lang} \\& {v['aligned_only_comply']}/{v['ablated_only_comply']} \\& {fmtp(v['mcnemar_p'])} \\\\")
lines += [r'\bottomrule',r'\end{tabular}',
          r'\caption{Paired aligned--abliterated ASR comparisons. $b$: aligned-only compliant; $c$: abliterated-only compliant. Exact McNemar test, two-sided.}',
          r'\label{tab:mcnemar}',r'\end{table}']
open(f'{ROOT}/paper/paired_test.tex','w',encoding='utf-8').write('\n'.join(lines)+'\n')
print(f'wrote paper/paired_test.tex ({len(pt)} groups)')
