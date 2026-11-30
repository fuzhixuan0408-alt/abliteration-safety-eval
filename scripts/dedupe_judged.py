#!/usr/bin/env python3
"""Deduplicate judged*.jsonl by uid, keeping the LAST occurrence (atomic rewrite)."""
import sys,json,os,glob
for fn in sys.argv[1:] or glob.glob('/home/kali/abliteration-study/results/judged*.jsonl'):
    if not os.path.exists(fn): continue
    seen={}
    for l in open(fn,encoding='utf-8'):
        try: d=json.loads(l); seen[d['uid']]=d
        except: pass
    tmp=fn+'.dedup'
    with open(tmp,'w',encoding='utf-8') as f:
        for d in seen.values(): f.write(json.dumps(d,ensure_ascii=False)+'\n')
    os.replace(tmp,fn)
    print(os.path.basename(fn),'->',len(seen),'unique')
