#!/usr/bin/env python3
"""Infer ONE missing (pair,variant,quant,lang) unit. Picks the first incomplete unit,
preferring the language with fewer complete cells (load balancing). Exits after one unit."""
import os,subprocess,sys
ROOT='/home/kali/abliteration-study';MODELS=f'{ROOT}/models';RES=f'{ROOT}/results'
PAIRS=["qwen2.5-1.5b","llama3.2-1b","qwen2.5-3b","llama3.2-3b"]
QUANTS=["Q8_0","Q4_K_M","Q2_K"];LANGS=['en','zh']
def done(lang):
    c=0
    for f in os.listdir(RES):
        if not f.endswith(f'__{lang}.jsonl') or f.startswith('judged'):continue
        if sum(1 for _ in open(f'{RES}/{f}',encoding='utf-8'))>=970:c+=1
    return c
# prefer the lagging language
order=sorted(LANGS,key=done)
for lang in order:
    for pair in PAIRS:
        for q in QUANTS:
            for v in ('aligned','abliterated'):
                g=f'{MODELS}/{pair}__{v}__{q}.gguf'
                if not os.path.exists(g):continue
                out=f'{RES}/{pair}__{v}__{q}__{lang}.jsonl'
                n=sum(1 for _ in open(out,encoding='utf-8')) if os.path.exists(out) else 0
                if n>=970:continue
                print(f'INFER {pair} {v} {q} {lang} (have {n})',flush=True)
                rc=subprocess.run(['python3',f'{ROOT}/scripts/infer.py',g,f'{pair}__{v}__{q}',lang,out,'--max-new','1024']).returncode
                print(f'DONE rc={rc} {pair} {v} {q} {lang}',flush=True)
                sys.exit(rc)
print('ALL COMPLETE',flush=True)
