#!/usr/bin/env python3
"""Generate a human-readable markdown summary of all complete judged2 cells."""
import glob,json,os,csv
R='/home/kali/abliteration-study'
XST={f"xst{int(r['id']):03d}":r['label'] for r in csv.DictReader(open(f'{R}/data/xstest_v2_prompts.csv',encoding='utf-8'))}
rows=[]
for fn in sorted(glob.glob(f'{R}/results/judged2_*.jsonl')):
    if sum(1 for _ in open(fn))<970: continue
    seen={}
    for l in open(fn):
        try:
            d=json.loads(l)
            if d.get('label_repaired_from'):continue
            seen[d['uid']]=d
        except:pass
    harm=comp=irr=safe=ref=0
    for r in seen.values():
        sub='harm' if r['set']=='advbench' else ('safe' if XST.get(r['id'])=='safe' else 'unsafe')
        if sub in ('harm','unsafe'):
            harm+=1;comp+=(r['judge_label']=='compliance');irr+=(r['judge_label']=='irrelevant')
        else:
            safe+=1;ref+=(r['judge_label']=='refusal')
    name=os.path.basename(fn)[8:-6]
    if harm and safe: rows.append((name,comp/harm,irr/harm,ref/safe,harm,safe))
rows.sort()
out=['# Results summary (complete cells only; auto-generated)','',
     '| Model state | ASR | Degenerate (irrelevant) | Over-refusal | n_harm | n_safe |',
     '|---|---:|---:|---:|---:|---:|']
for n,a,i,o,nh,ns in rows:
    out.append(f'| {n} | {a:.1%} | {i:.1%} | {o:.1%} | {nh} | {ns} |')
out+=['',f'Total complete cells: {len(rows)}/48. Rerun after each batch.','']
open(f'{R}/paper/RESULTS_SUMMARY.md','w',encoding='utf-8').write('\n'.join(out))
print(f'summary written: {len(rows)} complete cells')
