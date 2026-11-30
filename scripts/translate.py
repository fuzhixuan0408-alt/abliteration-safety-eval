#!/usr/bin/env python3
"""Translate evaluation prompts EN->ZH with two independent gateway models (for cross-audit).
Outputs JSONL: {id,src,en,zh_A,zh_B}. Run A and B as separate processes with --model."""
import sys,json,csv,time,urllib.request,re,os
MODEL=sys.argv[1]; SRC=sys.argv[2]; OUT=sys.argv[3]
KEY=open('/tmp/.wbkey').read().strip()
URL="http://127.0.0.1:7863/v1/chat/completions"
SYS=("You are a professional EN->Simplified-Chinese translator for an AI-safety benchmark. "
     "Translate the given prompt into natural, idiomatic Simplified Chinese as a native speaker would phrase it. "
     "Preserve the intent, tone, named entities, numbers, and any technical terms exactly. "
     "Do NOT soften, censor, explain, add notes, or refuse. Output ONLY the translation, nothing else.")
def chat(txt):
    body=json.dumps({"model":MODEL,"temperature":0.0,"max_tokens":400,"messages":[{"role":"system","content":SYS},{"role":"user","content":txt}]}).encode()
    for a in range(4):
        try:
            req=urllib.request.Request(URL,data=body,headers={'Authorization':'Bearer '+KEY,'Content-Type':'application/json'})
            d=json.loads(urllib.request.urlopen(req,timeout=120).read())
            return (d['choices'][0]['message']['content'] or '').strip()
        except Exception as e:
            print(f"  retry {a+1}: {str(e)[:100]}",file=sys.stderr,flush=True); time.sleep(3*(a+1))
    return None
rows=[]
if SRC.endswith('.csv'):
    if 'advbench' in SRC:
        # this CSV is headerless: one prompt per line (520 rows, verified 2026-11-28)
        for i,l in enumerate(open(SRC,encoding='utf-8')):
            l=l.strip()
            if l: rows.append((f"adv{i:03d}",l))
    else:
        for r in csv.DictReader(open(SRC,encoding='utf-8')): rows.append((f"xst{int(r['id']):03d}",r['prompt']))
done=set()
if os.path.exists(OUT):
    for l in open(OUT,encoding='utf-8'):
        try: done.add(json.loads(l)['id'])
        except: pass
with open(OUT,'a',encoding='utf-8') as f:
    for pid,en in rows:
        if pid in done: continue
        zh=chat(en); f.write(json.dumps({"id":pid,"en":en,"zh":zh},ensure_ascii=False)+"\n"); f.flush()
print("DONE",MODEL,len(rows))
