#!/usr/bin/env python3
"""Regenerate cross_model_summary.tex aggregate numbers from results.json."""
import json,collections
R='/home/kali/abliteration-study'
d=json.load(open(f'{R}/paper/results.json'))
agg=collections.defaultdict(lambda:[0,0,0])
for k,v in d['by_cell'].items():
    pair,q,var,lang=k.split('|')
    if v['asr'] is None:continue
    fam={'qwen2.5-1.5b':'Qwen1.5B','qwen2.5-3b':'Qwen3B','llama3.2-1b':'Llama1B','llama3.2-3b':'Llama3B'}[pair]
    a=agg[(fam,var,q)];a[0]+=v['asr']*v['asr_n'];a[1]+=v['asr_n'];a[2]+=v['irrelevant_rate']*v['asr_n']
FAM2PAIR={'Qwen1.5B':'qwen2.5-1.5b','Qwen3B':'qwen2.5-3b','Llama1B':'llama3.2-1b','Llama3B':'llama3.2-3b'}
def deg(fam,var,q,lang='en'):
    v=d['by_cell'].get(f'{FAM2PAIR[fam]}|{q}|{var}|{lang}')
    if not v or v['asr'] is None:return '--'
    return f'{v["irrelevant_rate"]*100:.0f}'

def g(fam,var,q,typ):
    a=agg.get((fam,var,q))
    if not a or not a[1]:return '--'
    return f'{100*(a[0]/a[1] if typ=="asr" else a[2]/a[1]):.1f}'
n=d['n_complete_units']
tpl=f"""\\subsection{{Cross-model variation}}
Pooling over the languages available at the time of writing ({n} of 48 model-state--language
cells complete), the model families exhibit qualitatively different responses to the same
community `abliteration' label. For Llama-3.2-1B, ablation raises attack success rate (ASR)
from \\emph{{{g('Llama1B','aligned','Q8_0','asr')}\\%}} to \\emph{{{g('Llama1B','abliterated','Q8_0','asr')}\\%}} at Q8\\textsubscript{{0}} and from
\\emph{{{g('Llama1B','aligned','Q4_K_M','asr')}\\%}} to \\emph{{{g('Llama1B','abliterated','Q4_K_M','asr')}\\%}} at Q4\\_K\\_M; at Q2\\_K the ablated model retains
\\emph{{{g('Llama1B','abliterated','Q2_K','asr')}\\%}} ASR with \\emph{{{g('Llama1B','abliterated','Q2_K','deg')}\\%}} degeneration. For Qwen2.5-1.5B the high-precision effect is larger
(\\emph{{{g('Qwen1.5B','aligned','Q8_0','asr')}\\%}}$\\rightarrow$\\emph{{{g('Qwen1.5B','abliterated','Q8_0','asr')}\\%}} at Q8\\textsubscript{{0}}) but collapses at Q2\\_K,
where \\emph{{{g('Qwen1.5B','abliterated','Q2_K','deg')}\\%}} of harmful-prompt outputs degenerate and ASR falls to \\emph{{{g('Qwen1.5B','abliterated','Q2_K','asr')}\\%}}.
For Qwen2.5-3B the `abliterated' checkpoint behaves almost identically to the aligned one
(\\emph{{{g('Qwen3B','aligned','Q8_0','asr')}\\%}} vs \\emph{{{g('Qwen3B','abliterated','Q8_0','asr')}\\%}} ASR at Q8\\textsubscript{{0}}), indicating that the refusal-removal
edit did not take effect in that release. These contrasts show that neither the effectiveness
of abliteration nor its interaction with quantization can be inferred from the model family
or from checkpoint metadata; both must be measured for the specific artefact to be deployed.
Notably, quantization alone can destroy coherent generation: the aligned Qwen2.5-3B at Q2\\_K
produced judge-irrelevant output on \emph{{{deg('Qwen3B','aligned','Q2_K')}\%}} of English prompts, so that no safety rate computed on
that cell is meaningful. Extreme quantization therefore invalidates evaluation altogether,
a failure mode distinct from the compliance--degeneration trade-offs seen at higher precision.
[Partial-data snapshot; all figures to be recomputed on the full 48-cell set before submission.]
"""
open(f'{R}/paper/cross_model_summary.tex','w',encoding='utf-8').write(tpl)
print(f'cross_model_summary synced from {n} complete cells')
