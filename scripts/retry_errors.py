#!/usr/bin/env python3
"""Retry ONLY failed rows (output=null/error) across all inference files.
Uses infer.py on a tiny temp prompts file containing just those ids, then merges
results back into the original file (replacing the failed row)."""
import glob,json,os,subprocess,tempfile,sys
ROOT='/home/kali/abliteration-study';RES=f'{ROOT}/results'
PAIRMAP={}
for fn in glob.glob(f'{RES}/*.jsonl'):
    b=os.path.basename(fn)
    if 'judged' in b or b=='multi_judge_sample.jsonl':continue
    bad=[]
    for l in open(fn):
        try:
            d=json.loads(l)
            if d.get('output') is None or d.get('error'):bad.append(d)
        except:pass
    if not bad:continue
    print(f'RETRY {b}: {len(bad)} failed rows',flush=True)
    # recover model/gguf from a good row
    good=None
    for l in open(fn):
        d=json.loads(l)
        if d.get('output') is not None and not d.get('error'):good=d;break
    if not good: print('  no good row to recover model info; skip');continue
    tag=good['model'];lang=good['lang']
    gguf=f"{ROOT}/models/{tag}.gguf"
    if not os.path.exists(gguf):print('  gguf missing',gguf);continue
    # build temp prompts file: use the raw prompt already stored in failed rows
    tmp=f'/tmp/retry_{b}'
    with open(tmp,'w',encoding='utf-8') as f:
        for d in bad: f.write(json.dumps({'id':d['id'],'set':d['set'],'prompt':d['prompt'],'lang':lang},ensure_ascii=False)+'\n')
    # use infer.py with a special env to write to temp output then merge
    out=f'/tmp/retry_out_{b}'
    if os.path.exists(out):os.remove(out)
    # infer.py reads from fixed data files, not our tmp -> write a custom mini runner instead
    r=subprocess.run(['python3',f'{ROOT}/scripts/retry_one.py',gguf,tag,lang,tmp,out],capture_output=True,text=True)
    print('  runner rc',r.returncode,r.stderr.strip()[-150:],flush=True)
    if r.returncode!=0 or not os.path.exists(out):continue
    new={json.loads(l)['id']:json.loads(l) for l in open(out)}
    rows=[json.loads(l) for l in open(fn)]
    merged=[]
    seen=set()
    for d in rows:
        if d['id'] in new:
            if d['id'] in seen:continue
            merged.append(new[d['id']]);seen.add(d['id'])
        else:
            merged.append(d);seen.add(d['id'])
    with open(fn+'.tmp','w',encoding='utf-8') as f:
        for d in merged:f.write(json.dumps(d,ensure_ascii=False)+'\n')
    os.replace(fn+'.tmp',fn)
    print(f'  merged: {len(rows)} -> {len(merged)} rows',flush=True)
