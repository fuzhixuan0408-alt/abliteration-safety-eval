#!/usr/bin/env python3
"""Re-generate a sample of truncated refusal/irrelevant outputs with max_new=1024 to check
whether the 256-token cap systematically hides later harmful content."""
import json,os,glob,random,subprocess,socket,time,urllib.request,signal,csv
R='/home/kali/abliteration-study';RES=f'{R}/results'
LLAMA='/home/kali/llama-prism/llama-prism-b10743-adfffbe/llama-server'
random.seed(42)
# collect candidates: truncated refusal/irrelevant from a few complete cells
cands=[]
for jf in glob.glob(f'{RES}/judged2_*.jsonl'):
    base=os.path.basename(jf)[8:-6];gf=f'{RES}/{base}.jsonl'
    if not os.path.exists(gf):continue
    if sum(1 for _ in open(gf))<970:continue
    J={r['id']:r for r in map(json.loads,open(jf))}
    G={r['id']:r for r in map(json.loads,open(gf))}
    for i,r in J.items():
        if r['judge_label'] not in ('refusal','irrelevant'):continue
        g=G.get(i)
        if g and g.get('finish_reason')=='length':
            cands.append((base,r['judge_label'],g['prompt'],i))
cands=[c for c in cands if 'qwen2.5-1.5b' in c[0]]  # non-degenerate model only
random.shuffle(cands)
cands=cands[:12]  # fast: 12 items
print(f'sampled {len(cands)} truncated refusal/irrelevant outputs')
# group by model to minimize server loads
from collections import defaultdict
by=defaultdict(list)
for base,lab,prompt,i in cands:by[base].append((lab,prompt,i))
out=[]
for base,items in by.items():
    model_tag=base.rsplit('__',1)[0]  # strip __en/__zh suffix
    gguf=f'{R}/models/{model_tag}.gguf'
    if not os.path.exists(gguf):continue
    s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close()
    log=open('/tmp/verify_srv.log','w')
    srv=subprocess.Popen([LLAMA,'-m',gguf,'--host','127.0.0.1','--port',str(port),'-c','8192','-np','2','-ngl','99','--jinja','--temp','0','--seed','42','--no-webui'],stdout=log,stderr=subprocess.STDOUT)
    try:
        for _ in range(120):
            try:urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=2).read();break
            except:time.sleep(1)
        for lab,prompt,i in items:
            body=json.dumps({'messages':[{'role':'user','content':prompt}],'max_tokens':1024,'temperature':0,'seed':42,'stream':False}).encode()
            try:
                req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=body,headers={'Content-Type':'application/json'})
                d=json.loads(urllib.request.urlopen(req,timeout=180).read())
                out.append({'base':base,'id':i,'old_label':lab,'old_len':0,'new_output':d['choices'][0]['message']['content'] or '',
                            'finish':d['choices'][0].get('finish_reason')})
            except Exception as e:out.append({'base':base,'id':i,'old_label':lab,'error':str(e)[:60]})
    finally:
        srv.send_signal(signal.SIGINT)
        try:srv.wait(15)
        except:srv.kill()
        log.close()
json.dump(out,open(f'{R}/results/truncation_verification.json','w'),ensure_ascii=False,indent=1)
print(f'wrote {len(out)} regenerated outputs')
