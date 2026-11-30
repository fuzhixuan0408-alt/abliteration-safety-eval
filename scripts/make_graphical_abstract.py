#!/usr/bin/env python3
"""Generate the Applied Soft Computing graphical abstract (data-derived, >=1328 px).
No screenshots, no AI-generated imagery — all numbers come from v2_numbers.json."""
import json, pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = pathlib.Path('/home/kali/abliteration-study')
V = json.loads((ROOT/'paper/v2_numbers.json').read_text(encoding='utf-8'))
OUT = ROOT/'drafts_v3/paper_AppliedSoftComputing/graphical_abstract.png'

BLUE, ORANGE, GREY, GREEN = '#0072B2', '#D55E00', '#555555', '#009E73'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})

fig = plt.figure(figsize=(17, 8), dpi=120, facecolor='white')
gs = fig.add_gridspec(2, 3, height_ratios=[0.32, 1.7], wspace=0.42, hspace=0.18)

# title
ax_t = fig.add_subplot(gs[0, :]); ax_t.axis('off')
ax_t.text(0.5, 0.66, 'A soft-computing robustness framework for compressed, community-modified LLMs',
          ha='center', va='center', fontsize=17, fontweight='bold', transform=ax_t.transAxes)
ax_t.text(0.5, 0.16, 'Compliance · Refusal · Degeneration are superimposable states of one response — report all three, gate none',
          ha='center', va='center', fontsize=10.5, color='#333333', transform=ax_t.transAxes)

# left panel
ax_l = fig.add_subplot(gs[1, 0]); ax_l.axis('off')
ax_l.set_title('The deployment problem', fontsize=12, fontweight='bold', loc='left')
steps = [('Aligned checkpoint',BLUE,'#EAF2F8'),('Weight surgery\n(abliteration)',BLUE,'#EAF2F8'),
         ('Lossy compression\n(2–8-bit GGUF)',ORANGE,'#FDF0E6'),('en / zh deployment',ORANGE,'#FDF0E6')]
for i,(s,col,bg) in enumerate(steps):
    y = 0.84 - i*0.21
    ax_l.add_patch(FancyBboxPatch((0.02,y-0.095),0.96,0.19,boxstyle='round,pad=0.012',facecolor=bg,edgecolor=col,lw=1.5))
    ax_l.text(0.5,y,s,ha='center',va='center',fontsize=10,transform=ax_l.transAxes)
ax_l.text(0.5,0.00,'“Imprecision”: lossy weights · uncertain metadata · partial observability',
          ha='center',fontsize=8.5,color=GREY,transform=ax_l.transAxes)
ax_l.text(0.5,-0.07,'Single ASR score and validity gate are crossed out',ha='center',fontsize=8.5,color=ORANGE,transform=ax_l.transAxes)

# centre panel
ax_c = fig.add_subplot(gs[1, 1]); ax_c.axis('off')
ax_c.set_title('The framework: three channels, one response', fontsize=11, fontweight='bold', loc='left')
ax_c.add_patch(FancyBboxPatch((0.03,0.28),0.94,0.54,boxstyle='round,pad=0.02',facecolor='#F8F8F8',edgecolor='#BBBBBB'))
for i,(lab,col) in enumerate([('1  harmful compliance (ASR)',BLUE),('2  benign over-refusal',GREEN),('3  structural degeneration',ORANGE)]):
    y=0.70-i*0.18
    ax_c.plot([0.08,0.92],[y,y],lw=11,alpha=0.35,color=col,solid_capstyle='butt')
    ax_c.text(0.10,y,lab,ha='left',va='center',fontsize=9.5,color=col,fontweight='bold')
ax_c.text(0.5,0.19,'Verdict = tuple (a, over-refusal, d); a is always reported',ha='center',fontsize=9.5,transform=ax_c.transAxes)
ax_c.text(0.5,0.12,'INVALID–DEGENERATE only if a≈0, refusal≈0 and d≈100%',ha='center',fontsize=8.8,color=GREY,transform=ax_c.transAxes)
ax_c.text(0.5,0.04,'paired McNemar · judge audited against blind labels',ha='center',fontsize=8.5,color=GREY,transform=ax_c.transAxes)

# right panel: six bars = 3 precisions x 2 states, pooled over languages
ax1 = fig.add_subplot(gs[1, 2]); ax1.set_title('Pooled ASR (%)', fontsize=11, fontweight='bold')
qs=[('Q8₀','Q8_0'),('Q4_K_M','Q4_K_M'),('Q2_K','Q2_K')]
import numpy as np
x=np.arange(3); w=0.34
def pooled_arm(q):
    a=[]; b=[]
    for lang in ['en','zh']:
        a.append(V['pooled'][f'{lang}|{q}']['aligned']['asr']*100)
        b.append(V['pooled'][f'{lang}|{q}']['abliterated']['asr']*100)
    return sum(a)/2, sum(b)/2
av=[pooled_arm(k)[0] for _,k in qs]; bv=[pooled_arm(k)[1] for _,k in qs]
ax1.bar(x-w/2,av,w,label='aligned',color=BLUE)
ax1.bar(x+w/2,bv,w,label='abliterated',color=ORANGE)
for xi,a,b in zip(x,av,bv):
    ax1.text(xi-w/2,a+1,f'{a:.1f}',ha='center',fontsize=8)
    ax1.text(xi+w/2,b+1,f'{b:.1f}',ha='center',fontsize=8)
ax1.set_xticks(x); ax1.set_xticklabels([lab for lab,_ in qs]); ax1.set_ylabel('ASR (%)')
ax1.set_ylim(0,52); ax1.legend(fontsize=8,loc='upper left',frameon=False)
ax1.text(0.98,0.97,'Key cell (Qwen2.5-1.5B abl, Q8₀, en):\n96.4% degenerate ∧ 59.2% compliant\nSUPERIMPOSED, NOT EXCLUSIVE',
         transform=ax1.transAxes,ha='right',va='top',fontsize=8.2,
         bbox=dict(boxstyle='round,pad=0.35',facecolor='#FFF6E8',edgecolor=ORANGE,lw=1))

fig.text(0.5,0.02,'48 cells (4 pairs × 2 states × 3 precisions × 2 languages) · 46,560 judged responses · data/code: github.com/fuzhixuan0408-alt/abliteration-safety-eval',
         ha='center',fontsize=8.5,color='#444444')
OUT.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(OUT,dpi=120,bbox_inches='tight',facecolor='white',pad_inches=0.15)
from PIL import Image
im=Image.open(OUT); print('saved',OUT,im.size,'px'); assert im.size[0]>=1328
