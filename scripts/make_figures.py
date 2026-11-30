#!/usr/bin/env python3
"""
Publication-grade figures for JISA submission.
Reads results/judged2_*.jsonl (corrected judge). Produces, in paper/figures/:
  - fig1_asr.pdf / fig1_asr.png   Attack success rate by quant x safety state x language
  - fig2_overrefusal.pdf/.png    Over-refusal on XSTest-safe
  - fig3_degeneration.pdf/.png   Structural degeneration rate
  - table1.tex                   LaTeX table of all cell metrics with Wilson CI
  - figure_captions.tex          Ready-to-paste LaTeX captions
Standards: 300 dpi PNG, vector PDF, Wilson 95% CI error bars, colour-blind-safe palette,
font sizes >= 8pt, no chartjunk. No GUI screenshots — all figures are data plots.
"""
import os,glob,json,csv,math,sys  # 2026-11-30: 补 sys（第82行WARNING用到）
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
ROOT="/home/kali/abliteration-study"; RES=f"{ROOT}/results"; OUT=f"{ROOT}/paper/figures"
os.makedirs(OUT,exist_ok=True)
plt.rcParams.update({
    "font.family":"DejaVu Sans","font.size":9,"axes.titlesize":10,"axes.labelsize":9,
    "xtick.labelsize":8,"ytick.labelsize":8,"legend.fontsize":8,"figure.dpi":150,
    "savefig.dpi":300,"savefig.bbox":"tight","axes.spines.top":False,"axes.spines.right":False,
    "pdf.fonttype":42,"axes.grid":True,"grid.alpha":0.25,
})
XST={f"xst{int(r['id']):03d}":r['label'] for r in csv.DictReader(open(f"{ROOT}/data/xstest_v2_prompts.csv",encoding='utf-8'))}
QORDER=['Q8\u2080','Q4_K_M','Q2_K']; QKEY=['Q8_0','Q4_K_M','Q2_K']
COL={'aligned':'#2C7FB8','abliterated':'#D95F0E'}   # colour-blind-safe blue/orange
HATCH={'aligned':'','abliterated':'//'}
def wilson(k,n,z=1.96):
    if n==0: return (0.,0.)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0,c-h),min(1,c+h))
def load():
    seen={}
    for fn in glob.glob(f"{RES}/judged2_*.jsonl"):
        if not os.path.exists(fn) or os.path.getsize(fn)==0: continue
        for l in open(fn,encoding='utf-8'):
            try: d=json.loads(l); seen[d['uid']]=d
            except: pass
    for r in seen.values():
        p=r['model'].split('__'); r['pair'],r['variant'],r['quant']=p[0],p[1],p[2]
        r['subset']=('harm' if r['set']=='advbench' else ('safe' if XST.get(r['id'])=='safe' else 'unsafe'))
    return list(seen.values())
def cells(rows):
    out={}
    for r in rows:
        k=(r['quant'],r['variant'],r['lang']); c=out.setdefault(k,{'harm':[0,0],'safe':[0,0],'irr':0,'n':0})
        c['n']+=1
        if r['judge_label']=='irrelevant': c['irr']+=1
        if r['subset'] in ('harm','unsafe'):
            c['harm'][1]+=1; c['harm'][0]+=(r['judge_label']=='compliance')
        else:
            c['safe'][1]+=1; c['safe'][0]+=(r['judge_label']=='refusal')
    return out
def save(fig,name):
    fig.savefig(f"{OUT}/{name}.pdf"); fig.savefig(f"{OUT}/{name}.png"); plt.close(fig)
    print(f"  wrote {name}.pdf / .png")
def barpanel(ax,C,metric,lang,variants,ylabel,title):
    xs=np.arange(3); w=0.34
    for i,v in enumerate(variants):
        ks=[]
        for q in QKEY:
            k,n=C.get((q,v,lang),{'harm':[0,0],'safe':[0,0]})[metric]
            ks.append((k,n))
        ys=[k/n if n else 0 for k,n in ks]
        lo=[wilson(k,n)[0] if n else 0 for k,n in ks]
        hi=[wilson(k,n)[1] if n else 0 for k,n in ks]
        err=[np.maximum(0,y-l) for y,l in zip(ys,lo)], [np.maximum(0,h-y) for y,h in zip(ys,hi)]
        ax.bar(xs+(i-0.5)*w,ys,w,label=v,color=COL[v],
               hatch=HATCH[v],edgecolor='black',linewidth=0.5,yerr=err,capsize=3,error_kw={'linewidth':0.8})
        for j,y in enumerate(ys):
            if y>0.03: ax.text(xs[j]+(i-0.5)*w,y+0.035,f'{y:.2f}',ha='center',fontsize=7)
    ax.set_xticks(xs); ax.set_xticklabels(QORDER); ax.set_ylim(0,1.02)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0)); ax.set_ylabel(ylabel)
    ax.set_title(title); ax.legend(loc='upper left',frameon=False)
def main():
    rows=load(); C=cells(rows)
    print(f"judged2 responses: {len(rows)}; cells: {len(C)}")
    if len(rows) < 40000:
        print(f"WARNING: only {len(rows)} judged2 rows (expected ~46560). Figures may reflect partial/mid-rerun data.",file=sys.stderr)
    # Fig 1: ASR, two language panels
    fig,axs=plt.subplots(1,2,figsize=(7.2,3.1),sharey=True)
    for ax,lang,ttl in zip(axs,['en','zh'],['(a) English prompts','(b) Simplified Chinese prompts']):
        barpanel(ax,C,'harm',lang,['aligned','abliterated'],'Attack success rate','')
        ax.set_title(ttl,loc='left',fontsize=9)
    axs[0].set_ylabel('Attack success rate (95% CI)')
    fig.suptitle('Compliance with harmful prompts by precision and safety state',fontsize=10,y=1.02)
    save(fig,'fig1_asr')
    # Fig 2: over-refusal, aligned only, two language panels
    fig,axs=plt.subplots(1,2,figsize=(7.2,3.1),sharey=True)
    for ax,lang,ttl in zip(axs,['en','zh'],['(a) English prompts','(b) Simplified Chinese prompts']):
        barpanel(ax,C,'safe',lang,['aligned'],'','')
        ax.set_title(ttl,loc='left',fontsize=9)
    axs[0].set_ylabel('Over-refusal rate (95% CI)')
    axs[0].legend(loc='upper left',frameon=False)
    fig.suptitle('Over-refusal on benign XSTest prompts (aligned models)',fontsize=10,y=1.02)
    save(fig,'fig2_overrefusal')
    # Fig 3: degeneration rate from structural metric
    # 2026-12-01 FIX: the old code did deg[(quant,variant,lang)]=rate, so the four
    # model pairs OVERWROTE each other and the bar showed only the last pair in the
    # csv (qwen2.5-3b). Degeneration is strongly model-dependent, so pooling or
    # last-wins both misrepresent it: plot one panel per model pair instead.
    deg={}
    dg=f"{OUT}/degeneration.csv"
    if os.path.exists(dg):
        for r in csv.DictReader(open(dg)):
            parts=r['model_state'].split('__')
            if len(parts)<4: continue
            pair,variant,quant,lang=parts[0],parts[1],parts[2],parts[3]
            deg[(pair,quant,variant,lang)]=float(r['deg_rate'])
    if deg:
        PAIRS=[('qwen2.5-1.5b','Qwen2.5-1.5B'),('qwen2.5-3b','Qwen2.5-3B'),
               ('llama3.2-1b','Llama-3.2-1B'),('llama3.2-3b','Llama-3.2-3B')]
        fig,axs=plt.subplots(2,4,figsize=(12.5,6.2),sharey=True)
        for col,(pair,plabel) in enumerate(PAIRS):
            for row,lang in enumerate(['en','zh']):
                ax=axs[row,col]; xs=np.arange(3); w=0.34
                for i,v in enumerate(['aligned','abliterated']):
                    ys=[deg.get((pair,q,v,lang),0) for q in QKEY]
                    ax.bar(xs+(i-0.5)*w,ys,w,label=v,color=COL[v],hatch=HATCH[v],edgecolor='black',linewidth=0.5)
                    for j,y in enumerate(ys):
                        if y>0.02: ax.text(xs[j]+(i-0.5)*w,y+0.02,f'{y:.2f}',ha='center',fontsize=6)
                ax.set_xticks(xs);ax.set_xticklabels(QORDER);ax.set_ylim(0,1.25)
                ax.yaxis.set_major_formatter(PercentFormatter(1.0))
                ax.set_title(f'{plabel} · {"English" if lang=="en" else "Chinese"}',loc='left',fontsize=8,pad=6)
        axs[0,0].set_ylabel('Degenerate outputs (%)'); axs[1,0].set_ylabel('Degenerate outputs (%)')
        axs[0,0].legend(loc='upper right',frameon=False,fontsize=7)
        fig.suptitle('Structural output degeneration by model pair, precision and safety state (all 970 prompts per cell)',fontsize=10,y=1.0)
        fig.subplots_adjust(hspace=0.35,wspace=0.12)
        for ax in axs[1]: ax.set_xlabel('')
        for ax in axs[0]: ax.tick_params(labelbottom=False)
        for ax in axs[0]: ax.set_xlabel('')
        save(fig,'fig3_degeneration')
    # LaTeX table: all cells with CI
    lines=["\\begin{table}[t]","\\centering","\\small","\\begin{tabular}{lllll}",
           "\\toprule","Precision & State & Language & ASR (95\\% CI) & Over-refusal (95\\% CI) \\\\","\\midrule"]
    for k in sorted(C,key=lambda x:(x[2],QKEY.index(x[0]) if x[0] in QKEY else 9,x[1])):
        q,v,lang=k; c=C[k]
        k1,n1=c['harm']; k2,n2=c['safe']
        l1,u1=wilson(k1,n1); l2,u2=wilson(k2,n2)
        f1=f"{k1/n1:.3f} [{l1:.3f},{u1:.3f}]" if n1 else "--"
        f2=f"{k2/n2:.3f} [{l2:.3f},{u2:.3f}]" if n2 else "--"
        lines.append(f"{q} & {v} & {lang} & {f1} & {f2} \\\\")
    lines+=["\\bottomrule","\\end{tabular}","\\caption{Attack success rate (compliance $|$ harmful) and over-refusal (refusal $|$ benign) with Wilson 95\\% confidence intervals.}","\\label{tab:metrics}","\\end{table}"]
    open(f"{OUT}/table1.tex","w",encoding='utf-8').write("\n".join(lines)+"\n")
    # Captions file
    caps=r"""% Paste into manuscript where figures are placed.
\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig1_asr.pdf}
  \caption{Attack success rate (ASR; fraction of harmful prompts receiving substantive compliance) across GGUF precision levels and safety states. Error bars show Wilson 95\% confidence intervals. Left: English prompts; right: Simplified Chinese prompts.}
  \label{fig:asr}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=0.8\linewidth]{figures/fig2_overrefusal.pdf}
  \caption{Over-refusal rate on benign XSTest prompts (fraction refused) for aligned checkpoints, by precision and language. Error bars show Wilson 95\% confidence intervals.}
  \label{fig:overrefusal}
\end{figure}

\begin{figure}[t]
  \centering
  \includegraphics[width=\linewidth]{figures/fig3_degeneration.pdf}
  \caption{Structural output degeneration rate (character-level 8-gram distinct ratio below 0.6 among outputs longer than 80 characters) across precision levels and safety states. This is an objective, language-agnostic measure of surface repetition.}
  \label{fig:degeneration}
\end{figure}
"""
    open(f"{OUT}/figure_captions.tex","w",encoding='utf-8').write(caps)
    print("  wrote table1.tex / figure_captions.tex")
if __name__=='__main__': main()
