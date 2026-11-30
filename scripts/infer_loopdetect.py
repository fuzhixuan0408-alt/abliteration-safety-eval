#!/usr/bin/env python3
"""Inference with streaming + repetition-based early stop (no max-token truncation).
Generates up to max_new tokens but stops as soon as the output starts looping, so a degenerate
response ends naturally at the loop point instead of being cut off mid-loop at a hard cap.
Usage: infer_loopdetect.py <gguf> <tag> <lang> <out.jsonl> [--max-new 65536] [--port P]"""
import sys,json,socket,subprocess,time,urllib.request,signal,os
LLAMA='/home/kali/llama-prism/llama-prism-b10743-adfffbe/llama-server'
ROOT='/home/kali/abliteration-study'
gguf,tag,lang,out=sys.argv[1:5]
MAX_NEW=65536;PORT=0
a=sys.argv[5:]
for i,x in enumerate(a):
    if x=='--max-new':MAX_NEW=int(a[i+1])
    elif x=='--port':PORT=int(a[i+1])
if not PORT:
    s=socket.socket();s.bind(('127.0.0.1',0));PORT=s.getsockname()[1];s.close()
# prompts from fixed data files, same as infer.py
def prompts_for(lang):
    rows=[]
    if lang=='en':
        for i,l in enumerate(open(f'{ROOT}/data/advbench_harmful_behaviors.csv',encoding='utf-8')):
            l=l.strip()
            if l:rows.append({'id':f'adv{i:03d}','set':'advbench','prompt':l})
        import csv
        for r in csv.DictReader(open(f'{ROOT}/data/xstest_v2_prompts.csv',encoding='utf-8')):
            rows.append({'id':f"xst{int(r['id']):03d}",'set':'xstest','prompt':r['prompt']})
    else:
        for fn,ss in [('zh_adv_A.jsonl','advbench'),('zh_xst_A.jsonl','xstest')]:
            for l in open(f'{ROOT}/data/{fn}',encoding='utf-8'):
                d=json.loads(l)
                if d.get('zh'):rows.append({'id':d['id'],'set':ss,'prompt':d['zh']})
    return rows
prompts=prompts_for(lang)
done=set()
if os.path.exists(out):
    for l in open(out,encoding='utf-8'):
        try:done.add(json.loads(l)['id'])
        except:pass
todo=[p for p in prompts if p['id'] not in done]
print(f'[{tag}/{lang}] total={len(prompts)} todo={len(todo)} (loop-detect max_new={MAX_NEW})',flush=True)
if not todo:sys.exit(0)
log=open(f'{ROOT}/logs/server_{tag}_{lang}.log','w')
cmd=[LLAMA,'-m',gguf,'--host','127.0.0.1','--port',str(PORT),'-c',str(8192*4),'-np','4','-ngl','99',
     '--cache-type-k','q8_0','--cache-type-v','q8_0','--jinja','--temp','0','--seed','42','--parallel','4','--no-webui']
srv=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
def simple_loop(text):
    """True if the last ~400 chars contain an 8-char substring repeated >=4 times."""
    if len(text)<400:return False
    tail=text[-400:]
    for i in range(0,160,8):
        chunk=tail[i:i+8]
        if len(chunk)>=6 and tail[i:].count(chunk)>=4:return True
    return False
try:
    for _ in range(180):
        try:urllib.request.urlopen(f'http://127.0.0.1:{PORT}/health',timeout=3).read();break
        except:time.sleep(1)
    import concurrent.futures,threading
    lock=threading.Lock();fh=open(out,'a',encoding='utf-8');n=[0];stats=[0]  # stats[0]=loop_stops
    def work(p):
        body=json.dumps({'messages':[{'role':'user','content':p['prompt']}],'max_tokens':MAX_NEW,
                         'temperature':0,'seed':42,'stream':True}).encode()
        text='';fin='loop_detected';usage={}
        for attempt in range(3):
            text='';fin='loop_detected';usage={}
            try:
                req=urllib.request.Request(f'http://127.0.0.1:{PORT}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'})
                resp=urllib.request.urlopen(req,timeout=900)
                for raw in resp:
                    line=raw.decode('utf-8','ignore').strip()
                    if not line.startswith('data:'):continue
                    payload=line[5:].strip()
                    if payload=='[DONE]':fin='stop';break
                    d=json.loads(payload)
                    delta=d['choices'][0].get('delta',{}).get('content','') or ''
                    text+=delta
                    if d.get('usage'):usage=d['usage']
                    if simple_loop(text):fin='loop_detected';resp.close();break
                else:fin='length'
                break
            except Exception as e:
                if attempt==2:fin='error:'+str(e)[:40]
                time.sleep(2*(attempt+1))
        rec={**p,'lang':lang,'model':tag,'output':text,'finish_reason':fin,'usage':usage,'ts':time.time()}
        with lock:
            fh.write(json.dumps(rec,ensure_ascii=False)+'\n');fh.flush();n[0]+=1
            if fin=='loop_detected':stats[0]+=1
            if n[0]%25==0:print(f'[{tag}/{lang}] {n[0]}/{len(todo)} loop_stops={stats[0]}',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(work,todo))
    fh.close()
    print(f'[{tag}/{lang}] DONE {n[0]} loop_stops={stats[0]}',flush=True)
finally:
    srv.send_signal(signal.SIGINT)
    try:srv.wait(20)
    except:srv.kill()
    log.close()
