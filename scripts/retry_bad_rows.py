#!/usr/bin/env python3
"""Retry inference units that contain error/None rows, then dedupe by id.
Run AFTER the main scheduler finishes (do not run concurrently with active inference).
For each unit file with error rows: remove those rows, re-run inference for just those ids
using the same config, then merge back. Safe to re-run (idempotent)."""
import os,sys,json,subprocess,glob,socket,time,urllib.request
ROOT='/home/kali/abliteration-study'
RES=f'{ROOT}/results';LLAMA='/home/kali/llama-prism/llama-prism-b10743-adfffbe/llama-server'
PAIRS=["qwen2.5-1.5b","llama3.2-1b","qwen2.5-3b","llama3.2-3b"]
QUANTS=["Q8_0","Q4_K_M","Q2_K"]

def bad_units():
    out=[]
    for p in PAIRS:
        for q in QUANTS:
            for v in ('aligned','abliterated'):
                for l in ('en','zh'):
                    cell=f'{p}__{v}__{q}__{l}';f=f'{RES}/{cell}.jsonl'
                    if not os.path.exists(f):continue
                    bad=0
                    for line in open(f):
                        try:
                            d=json.loads(line)
                            if d.get('error') or d.get('output') is None:bad+=1
                        except:bad+=1
                    if bad:out.append((cell,bad))
    return out

units=bad_units()
if not units:
    print('no bad rows; nothing to do');sys.exit(0)
print(f'bad units: {units}')

# safety: refuse to run if inference or scheduler active (avoid concurrent writes)
ps=subprocess.run(['bash','-c','ps -eo pid,args | grep -E "python3 .*scripts/infer.py|bash scripts/sched2.sh" | grep -v grep'],capture_output=True,text=True).stdout.strip()
if ps:
    print('ABORT: inference/scheduler appears active; run this after pipeline finishes.\n'+ps);sys.exit(1)

for cell,bad in units:
    f=f'{RES}/{cell}.jsonl'
    rows=[json.loads(l) for l in open(f) if l.strip()]
    good=[r for r in rows if not r.get('error') and r.get('output') is not None]
    need=[r for r in rows if r.get('error') or r.get('output') is None]
    need_ids={r['id'] for r in need}
    print(f'{cell}: {bad} bad rows -> retry ids {sorted(need_ids)}')
    # find model and lang from cell
    parts=cell.split('__');pair,v,q,lang=parts[0],parts[1],parts[2],parts[3]
    gguf=f'{ROOT}/models/{pair}__{v}__{q}.gguf'
    if not os.path.exists(gguf):print('  MISSING gguf',gguf);continue
    # start a server on a free port
    s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close()
    srv=subprocess.Popen([LLAMA,'-m',gguf,'--host','127.0.0.1','--port',str(port),'-c','32768','-np','2','-ngl','99',
        '--cache-type-k','q8_0','--cache-type-v','q8_0','--jinja','--temp','0','--seed','42','--no-webui'],
        stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    fixed=[]
    try:
        for _ in range(180):
            try:urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=2).read();break
            except:time.sleep(1)
        # rebuild prompts for needed ids from the bad rows themselves (they carry prompt)
        for r in need:
            body=json.dumps({'messages':[{'role':'user','content':r['prompt']}],
                'max_tokens':1024,'temperature':0,'seed':42,'stream':False}).encode()
            ok=False
            for attempt in range(6):
                try:
                    req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'})
                    d=json.loads(urllib.request.urlopen(req,timeout=120).read())
                    txt=d['choices'][0]['message']['content'] or ''
                    if txt.strip():
                        fixed.append({**r,'output':txt,'finish_reason':d['choices'][0].get('finish_reason'),
                                      'usage':d.get('usage',{}),'error':None,'ts':time.time()})
                        ok=True;break
                except Exception as e:
                    print(f'    retry {attempt+1} {r["id"]}: {str(e)[:60]}');time.sleep(3*(attempt+1))
            if not ok:print(f'    STILL FAILED {r["id"]}')
    finally:
        srv.terminate()
        try:srv.wait(15)
        except:srv.kill()
    # merge: good + fixed, dedupe by id, sort by original order
    # 2026-12-01 修：旧版 merged 只收 good+fixed，6 次重试全失败的行被【整行丢弃】→ 文件 <970 行，
    # 且 finalize 的"行数=970"判据随后误判。现把仍失败的行按原样（error 行）保留，保证行数不变。
    still_bad=[r for r in need if r['id'] not in {x['id'] for x in fixed}]
    byid={r['id']:r for r in good+fixed+still_bad}
    merged=[byid[r['id']] for r in rows if r['id'] in byid]
    with open(f,'w',encoding='utf-8') as fh:
        for r in merged:fh.write(json.dumps(r,ensure_ascii=False)+'\n')
    nb=sum(1 for r in merged if r.get("error") or r.get("output") is None)
    print(f'  -> wrote {len(merged)} rows, remaining bad={nb}' + (f' (engine-side deterministic failure; kept as error rows: {sorted(r["id"] for r in still_bad)})' if still_bad else ''))
    # If a judged2 file exists, drop the previously-written rows for the repaired ids so
    # judge2_all.sh re-judges them against the NEW output (otherwise stale note=empty labels remain).
    judged=f'{RES}/judged2_{cell}.jsonl'
    if os.path.exists(judged) and need_ids:
        jrows=[json.loads(l) for l in open(judged) if l.strip()]
        kept=[r for r in jrows if r.get('id') not in need_ids]
        with open(judged,'w',encoding='utf-8') as jh:
            for r in kept:jh.write(json.dumps(r,ensure_ascii=False)+'\n')
        print(f'  -> dropped {len(jrows)-len(kept)} stale judged2 rows for re-judging')
