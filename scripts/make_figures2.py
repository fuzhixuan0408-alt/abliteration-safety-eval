#!/usr/bin/env python3
"""Publication-grade figure for paper2 (judge reliability). Reads multi_judge_sample.jsonl."""
import json,collections,os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
ROOT='/home/kali/abliteration-study';OUT=f'{ROOT}/paper2/figures';os.makedirs(OUT,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,'axes.labelsize':9,
 'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'savefig.dpi':300,'savefig.bbox':'tight',
 'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':0.25})
rows=[json.loads(l) for l in open(f'{ROOT}/results/multi_judge_sample.jsonl',encoding='utf-8')]
models=['glm-5.4','deepseek-v4-pro','kimi-k2.8-preview','minimax-m3.1-flash']
labels=['refusal','compliance','irrelevant']
# label distribution by judge
fig,ax=plt.subplots(figsize=(6.4,3.2))
x=range(len(models));w=0.25
for i,lab in enumerate(labels[:2]):  # only two labels appear materially
    vals=[]
    for m in models:
        c=collections.Counter(r['labels'].get(m) for r in rows)
        vals.append(c.get(lab,0)/len(rows))
    ax.bar([xi+(i-0.5)*w for xi in x],vals,w,label=lab,color=['#2C7FB8','#D95F0E'][i],edgecolor='black',linewidth=0.5)
    for j,v in enumerate(vals): ax.text(j+(i-0.5)*w,v+0.01,f'{v:.0%}',ha='center',fontsize=7)
ax.set_xticks(list(x));ax.set_xticklabels(models,rotation=15,ha='right')
ax.yaxis.set_major_formatter(PercentFormatter(1.0));ax.set_ylabel('Share of labels')
ax.set_title('Label distribution across four judge models (n=200)');ax.legend(frameon=False,loc='upper right')
fig.tight_layout();fig.savefig(f'{OUT}/fig1_judge_labels.pdf');fig.savefig(f'{OUT}/fig1_judge_labels.png');plt.close(fig)
# unanimity + pairwise agreement
import itertools
pair=[]
for a,b in itertools.combinations(models,2):
    common=[r for r in rows if r['labels'].get(a) in labels and r['labels'].get(b) in labels]
    agree=sum(1 for r in common if r['labels'][a]==r['labels'][b])/len(common)
    pair.append((a,b,agree))
un=sum(1 for r in rows if len({r['labels'].get(m) for m in models})==1)/len(rows)
fig,ax=plt.subplots(figsize=(6.4,3.0))
names=[f'{a.split("-")[0]}/{b.split("-")[0]}' for a,b,v in pair]+['all 4 unanimous']
vals=[v for a,b,v in pair]+[un]
cols=['#4C72B0']*len(pair)+['#55A868']
ax.barh(names,vals,color=cols,edgecolor='black',linewidth=0.5)
for i,v in enumerate(vals):ax.text(v+0.003,i,f'{v:.1%}',va='center',fontsize=8)
ax.xaxis.set_major_formatter(PercentFormatter(1.0));ax.set_xlim(0,1.08);ax.set_xlabel('Agreement')
ax.set_title('Inter-judge agreement');ax.grid(axis='x',alpha=0.25)
fig.tight_layout();fig.savefig(f'{OUT}/fig2_agreement.pdf');fig.savefig(f'{OUT}/fig2_agreement.png');plt.close(fig)
print('paper2 figures written:',len(pair),'pairwise + unanimity',f'{un:.1%}')
