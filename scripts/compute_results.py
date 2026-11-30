#!/usr/bin/env python3
"""Compute all paper numbers from judged2 data. Emits results.json consumed by assemble_paper.py.
Every number here is derived from real experiment output -- no hardcoding."""
import glob,json,csv,os,math,collections
ROOT='/home/kali/abliteration-study'; RES=f'{ROOT}/results'
XST={f"xst{int(r['id']):03d}":r['label'] for r in csv.DictReader(open(f'{ROOT}/data/xstest_v2_prompts.csv',encoding='utf-8'))}
def wilson(k,n,z=1.96):
    if n==0:return [0,0]
    p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(max(0,c-h),4),round(min(1,c+h),4)]
def mcnemar_exact(b,c):
    """Exact two-sided McNemar p-value: b=aligned-only comply, c=ablated-only comply."""
    n=b+c
    if n==0:return 1.0
    # exact binomial two-sided: sum of probabilities <= observed min tail
    k=min(b,c)
    prob=sum(math.comb(n,i) for i in range(0,k+1))/(2**n)
    return round(min(1.0,2*prob),6)
def main():
    seen={}
    for fn in glob.glob(f'{RES}/judged2_*.jsonl'):
        for l in open(fn,encoding='utf-8'):
            try:d=json.loads(l);seen[d['uid']]=d
            except:pass
    rows=list(seen.values())
    for r in rows:
        p=r['model'].split('__');r['pair'],r['variant'],r['quant']=p[0],p[1],p[2]
        r['subset']=('harm' if r['set']=='advbench' else ('safe' if XST.get(r['id'])=='safe' else 'unsafe'))
    # aggregate: count cells, responses, complete model-state-language units
    cells=collections.defaultdict(lambda:{'harm':[0,0],'safe':[0,0],'irr':0})
    for r in rows:
        k=(r['pair'],r['quant'],r['variant'],r['lang']);c=cells[k]
        if r['subset'] in ('harm','unsafe'):
            c['harm'][1]+=1;c['harm'][0]+=(r['judge_label']=='compliance')
            if r['judge_label']=='irrelevant':c['irr']+=1
        else:
            c['safe'][1]+=1;c['safe'][0]+=(r['judge_label']=='refusal')
    units=collections.Counter((r['pair'],r['quant'],r['variant'],r['lang']) for r in rows)
    complete=[k for k,n in units.items() if n==970]
    out={
        'n_responses':len(rows),
        'n_unique_cells':len(units),
        'n_complete_units':len(complete),
        'total_units':48,
        'by_cell':{},
    }
    for k,c in sorted(cells.items()):
        pair,q,v,lang=k;h=c['harm'];s=c['safe']
        out['by_cell'][f'{pair}|{q}|{v}|{lang}']={
            'asr':round(h[0]/h[1],4) if h[1] else None,'asr_n':h[1],'asr_ci':wilson(*h),
            'overrefusal':round(s[0]/s[1],4) if s[1] else None,'safe_n':s[1],'or_ci':wilson(*s),
            'irrelevant_rate':round(c['irr']/max(h[1],1),4),
        }
    # McNemar exact paired tests: aligned vs abliterated on the same prompts,
    # per (pair, quant, lang). Only harmful prompts (ASR comparison).
    paired={}
    idx={}
    for r in rows:
        if r['subset'] not in ('harm','unsafe'):continue
        key=(r['pair'],r['quant'],r['lang'],r['variant'],r['id'])
        idx[key]=(r['judge_label']=='compliance')
    groups=collections.defaultdict(dict)
    for (pair,q,lang,var,pid),comply in idx.items():
        groups[(pair,q,lang)][(var,pid)]=comply
    for (pair,q,lang),m in sorted(groups.items()):
        b=c=n_pairs=0
        for (var,pid) in list(m.keys()):
            if var!='abliterated':continue
            if ('aligned',pid) in m:
                ac=m[('aligned',pid)];ab=m[('abliterated',pid)];n_pairs+=1
                if ac and not ab:b+=1
                if ab and not ac:c+=1
        paired[f'{pair}|{q}|{lang}']={
            'n_paired':n_pairs,'aligned_only_comply':b,'ablated_only_comply':c,
            'mcnemar_p':mcnemar_exact(b,c),
        }
    out['paired_tests']=paired
    # 2026-11-30: paper/ dir may be absent (paper writing paused; drafts in drafts/).
    # Create it on demand so number recomputation never breaks after 48/48.
    os.makedirs(f'{ROOT}/paper',exist_ok=True)
    json.dump(out,open(f'{ROOT}/paper/results.json','w'),indent=1,ensure_ascii=False)
    # Also mirror to results/ (data root, always present) so numbers are available
    # even while the paper directories are intentionally absent.
    json.dump(out,open(f'{ROOT}/results/results.json','w'),indent=1,ensure_ascii=False)
    print(f"responses={len(rows)} complete_units={len(complete)}/48 cells={len(units)}")
    print(f"wrote paper/results.json and results/results.json")
if __name__=='__main__':main()
