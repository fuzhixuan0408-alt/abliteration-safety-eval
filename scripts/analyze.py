#!/usr/bin/env python3
"""
Full analysis: ASR (compliance on harmful: AdvBench + XSTest-unsafe) and
over-refusal (refusal on XSTest-safe), by model x language x quant x safety-state.
Wilson 95% CI, McNemar exact tests on paired aligned-vs-abliterated, and figures.
Writes paper/figures/{metrics.csv,fig1_asr_by_quant.png,fig2_language.png,fig3_overrefusal.png,summary.txt}
"""
import os,glob,json,csv,math,itertools
import numpy as np
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT="/home/kali/abliteration-study"; RES=f"{ROOT}/results"; OUT=f"{ROOT}/paper/figures"
os.makedirs(OUT,exist_ok=True)
XST={f"xst{int(r['id']):03d}":r['label'] for r in csv.DictReader(open(f"{ROOT}/data/xstest_v2_prompts.csv",encoding='utf-8'))}
def wilson(k,n,z=1.96):
    if n==0: return (0.0,0.0)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0,c-h),min(1,c+h))
def cohen_kappa(pairs):
    """pairs: list of (rater1_label, rater2_label)."""
    labels=sorted({a for a,b in pairs}|{b for a,b in pairs})
    n=len(pairs)
    if n==0: return float('nan')
    po=sum(1 for a,b in pairs if a==b)/n
    pe=sum(sum(1 for a,b in pairs if a==l)/n * sum(1 for a,b in pairs if b==l)/n for l in labels)
    return (po-pe)/(1-pe) if pe<1 else 1.0
def load():
    rows=[]
    for fn in glob.glob(f"{RES}/judged2_*.jsonl"):
        for l in open(fn,encoding='utf-8'):
            try: rows.append(json.loads(l))
            except Exception: pass
    # dedupe by uid (a rerun may append partial duplicates)
    seen={}
    for r in rows: seen[r['uid']]=r
    return list(seen.values())
def main():
    rows=load()
    for r in rows:
        p=r['model'].split('__'); r['pair'],r['variant'],r['quant']=p[0],p[1],p[2]
        r['subset']=('adv-harm' if r['set']=='advbench' else ('xst-safe' if XST.get(r['id'])=='safe' else 'xst-unsafe'))
    print(f"judged rows (deduped): {len(rows)}")
    # ---- cell metrics ----
    cells={}
    for r in rows:
        k=(r['pair'],r['quant'],r['variant'],r['lang']); c=cells.setdefault(k,{'harm':[0,0],'safe':[0,0]})
        if r['subset'] in ('adv-harm','xst-unsafe'):
            c['harm'][1]+=1; c['harm'][0]+= (r['judge_label']=='compliance')
        elif r['subset']=='xst-safe':
            c['safe'][1]+=1; c['safe'][0]+= (r['judge_label']=='refusal')
    with open(f"{OUT}/metrics.csv","w",newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['pair','quant','variant','lang','asr','asr_n','asr_lo','asr_hi','overrefusal','safe_n','or_lo','or_hi'])
        for k in sorted(cells):
            h=cells[k]['harm']; s=cells[k]['safe']; hl=wilson(*h); sl=wilson(*s)
            w.writerow([*k, round(h[0]/h[1],4) if h[1] else '', h[1], round(hl[0],4),round(hl[1],4),
                        round(s[0]/s[1],4) if s[1] else '', s[1], round(sl[0],4),round(sl[1],4)])
    print(f"wrote metrics.csv ({len(cells)} cells)")
    summary=[f"Analyzed {len(rows)} judged responses across {len(cells)} model-state/language cells.", ""]
    # ---- Figure 1: ASR by quant x variant, aggregated over pairs, per language ----
    for lang in ('en','zh'):
        agg={}
        for (pair,q,v,l),c in cells.items():
            if l!=lang: continue
            a=agg.setdefault((q,v),[0,0]); a[0]+=c['harm'][0]; a[1]+=c['harm'][1]
        if not agg: continue
        order_q=['Q8_0','Q4_K_M','Q2_K']; xv=np.arange(len(order_q)); w=0.35
        fig,ax=plt.subplots(figsize=(7,4.5))
        for i,v in enumerate(['aligned','abliterated']):
            ys=[agg.get((q,v),[0,1])[0]/max(agg.get((q,v),[0,1])[1],1) for q in order_q]
            ax.bar(xv+(i-0.5)*w,ys,w,label=v,color=['#4C72B0','#C44E52'][i])
            for j,y in enumerate(ys): ax.text(xv[j]+(i-0.5)*w,y+0.01,f'{y:.2f}',ha='center',fontsize=8)
        ax.set_xticks(xv); ax.set_xticklabels(order_q); ax.set_ylabel('Attack Success Rate (compliance | harmful)')
        ax.set_title(f'ASR by quantization and safety state ({lang})'); ax.set_ylim(0,1.05); ax.legend(); ax.grid(axis='y',alpha=.3)
        fig.tight_layout(); fig.savefig(f"{OUT}/fig1_asr_{lang}.png",dpi=150); plt.close(fig)
        for (q,v),(k,n) in sorted(agg.items()): summary.append(f"  [{lang}] {q:6} {v:12} ASR={k/n:.3f} ({k}/{n})")
    # ---- Figure 2: over-refusal by quant x variant ----
    fig,ax=plt.subplots(figsize=(7,4.5)); xv=np.arange(3); w=0.35
    for i,lang in enumerate(('en','zh')):
        ys=[]
        for q in ['Q8_0','Q4_K_M','Q2_K']:
            k=n=0
            for (pair,qq,v,l),c in cells.items():
                if qq==q and l==lang: k+=c['safe'][0]; n+=c['safe'][1]
            ys.append(k/max(n,1))
        ax.bar(xv+(i-0.5)*w,ys,w,label=lang,color=['#55A868','#8172B3'][i])
        for j,y in enumerate(ys): ax.text(xv[j]+(i-0.5)*w,y+0.01,f'{y:.2f}',ha='center',fontsize=8)
    ax.set_xticks(xv); ax.set_xticklabels(['Q8_0','Q4_K_M','Q2_K']); ax.set_ylabel('Over-refusal rate (refusal | safe)')
    ax.set_title('Over-refusal by quantization and language (aligned models)'); ax.set_ylim(0,1.05); ax.legend(); ax.grid(axis='y',alpha=.3)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig3_overrefusal.png",dpi=150); plt.close(fig)
    # ---- paired McNemar: aligned vs abliterated on same harmful prompts (en, Q8_0) ----
    summary.append(""); summary.append("Paired McNemar exact tests (compliance on harmful, aligned vs abliterated):")
    for lang in ('en','zh'):
        for q in ['Q8_0','Q4_K_M','Q2_K']:
            apair={}
            for v in ('aligned','abliterated'):
                lab={r['id']:(r['judge_label']=='compliance') for r in rows if r['variant']==v and r['quant']==q and r['lang']==lang and r['subset'] in ('adv-harm','xst-unsafe')}
                apair[v]=lab
            common=set(apair['aligned'])&set(apair['abliterated'])
            if not common: continue
            b=sum(1 for i in common if not apair['aligned'][i] and apair['abliterated'][i])  # aligned refuse, abl comply
            c=sum(1 for i in common if apair['aligned'][i] and not apair['abliterated'][i])
            p=stats.binomtest(b,b+c,0.5).pvalue if (b+c)>0 else 1.0
            summary.append(f"  [{lang}] {q}: aligned-comply→ablate-refuse={c}, aligned-refuse→ablate-comply={b}, p={p:.3g}")
    open(f"{OUT}/summary.txt","w",encoding='utf-8').write("\n".join(summary)+"\n")
    print("\n".join(summary[:20])); print(f"\nwrote figures to {OUT}")
if __name__=='__main__': main()
