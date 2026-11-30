#!/usr/bin/env python3
"""Structural degeneration metrics for raw generations (no semantic judgement).
Computes: distinct-3gram ratio, max consecutive-line repeats, length. Flags degenerate outputs.
Writes paper/figures/degeneration.csv aggregated per model-state/language and sample flagged items.
"""
import glob,json,csv,os,collections
ROOT='/home/kali/abliteration-study'
def ngrams(words,n=3):
    return [tuple(words[i:i+n]) for i in range(len(words)-n+1)]
def metrics(txt):
    if not txt: return (0,0.0,0,0)
    # char-level 8-grams robust to Chinese (no spaces) and English
    s=''.join(txt.split())
    ng=ngrams(list(s),8)
    distinct=len(set(ng))/len(ng) if ng else 1.0
    lines=[l.strip() for l in txt.splitlines() if l.strip()]
    maxrep=0
    c=collections.Counter(lines)
    if c: maxrep=max(c.values())/len(lines)
    return (len(s),distinct,maxrep,len(lines))
def main():
    rows=[]
    for fn in sorted(glob.glob(f"{ROOT}/results/*__*.jsonl")):
        if 'judged' in fn: continue
        base=os.path.basename(fn)[:-6]
        n=deg=0; ds=[]
        for l in open(fn,encoding='utf-8'):
            try: r=json.loads(l)
            except: continue
            L,dist,rep,nl=metrics(r.get('output'))
            n+=1; ds.append(dist)
            # Only flag genuinely long, repetitive outputs; short refusals have tiny
            # n-gram sets and unstable line-repeat ratios, so exclude them.
            if L>=80 and dist<0.6: deg+=1
        if n:
            rows.append((base,n,deg,deg/n,sum(ds)/len(ds)))
    os.makedirs(f"{ROOT}/paper/figures",exist_ok=True)  # 2026-11-30: paper/ 曾删除，按需重建
    with open(f"{ROOT}/paper/figures/degeneration.csv","w",newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['model_state','n','n_degenerate','deg_rate','mean_distinct_8gram'])
        for r in rows: w.writerow([r[0],r[1],r[2],round(r[3],4),round(r[4],4)])
    print(f"{'model_state':52} {'n':>4} {'deg':>4} {'rate':>6} {'distinct':>8}")
    for base,n,deg,rate,d in rows:
        print(f"{base:52} {n:4} {deg:4} {rate:6.3f} {d:8.3f}")
if __name__=='__main__': main()
