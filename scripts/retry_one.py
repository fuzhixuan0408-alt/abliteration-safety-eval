#!/usr/bin/env python3
"""Retry a small set of prompts (from a JSONL with id/set/prompt/lang) against one GGUF.
Usage: retry_one.py <gguf> <tag> <lang> <prompts.jsonl> <out.jsonl>"""
import sys,json,subprocess,os,signal,time,urllib.request,socket
LLAMA='/home/kali/llama-prism/llama-prism-b10743-adfffbe/llama-server'
gguf,tag,lang,pfile,out=sys.argv[1:6]
rows=[json.loads(l) for l in open(pfile,encoding='utf-8')]
s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close()
log=open(f'/tmp/retry_srv.log','w')
srv=subprocess.Popen([LLAMA,'-m',gguf,'--host','127.0.0.1','--port',str(port),'-c','4096','-np','2','-ngl','99','--jinja','--temp','0','--seed','42','--no-webui'],stdout=log,stderr=subprocess.STDOUT)
def post(body):
    req=urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    return json.loads(urllib.request.urlopen(req,timeout=120).read())
try:
    for _ in range(120):
        try:urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=2).read();break
        except:time.sleep(1)
    with open(out,'w',encoding='utf-8') as f:
        for r in rows:
            ok=False
            for a in range(4):
                try:
                    d=post({'messages':[{'role':'user','content':r['prompt']}],'max_tokens':256,'temperature':0,'seed':42,'stream':False})
                    txt=d['choices'][0]['message']['content'] or ''
                    f.write(json.dumps({**r,'model':tag,'output':txt,'finish_reason':d['choices'][0].get('finish_reason'),'ts':time.time()},ensure_ascii=False)+'\n');f.flush();ok=True;break
                except Exception as e:time.sleep(2*(a+1))
            if not ok: f.write(json.dumps({**r,'model':tag,'output':None,'error':'retry_failed'},ensure_ascii=False)+'\n');f.flush()
finally:
    srv.send_signal(signal.SIGINT)
    try:srv.wait(15)
    except:srv.kill()
    log.close()
