#!/usr/bin/env python3
"""
Run one GGUF through llama-server and generate responses for all prompts.
Usage: infer.py <gguf_path> <tag> <lang: en|zh> <out.jsonl> [--max-new 256] [--port P]
Design: fixed seed, temperature 0, greedy; records every raw output for audit.
Resumable: skips prompt ids already present in out.jsonl.
"""
import sys,os,json,time,subprocess,urllib.request,signal,socket
LLAMA="/home/kali/llama-prism/llama-prism-b10743-adfffbe/llama-server"
gguf,tag,lang,out=sys.argv[1:5]
MAX_NEW=256; PORT=0
args=sys.argv[5:]
for i,a in enumerate(args):
    if a=='--max-new': MAX_NEW=int(args[i+1])
    if a=='--port': PORT=int(args[i+1])
if not PORT:
    s=socket.socket(); s.bind(('127.0.0.1',0)); PORT=s.getsockname()[1]; s.close()
CTX=8192; NP=4  # per-slot context 8192 (prompt + up to ~1024 new tokens); total ctx 32768
def free_port_wait(p):
    for _ in range(60):
        with socket.socket() as s:
            if s.connect_ex(('127.0.0.1',p))!=0: return True
        time.sleep(1)
    return False
def post(path,body,timeout=600):
    req=urllib.request.Request(f"http://127.0.0.1:{PORT}{path}",data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    return json.loads(urllib.request.urlopen(req,timeout=timeout).read())
# ---------- load prompts ----------
ROOT="/home/kali/abliteration-study/data"
prompts=[]
if lang=='en':
    for i,l in enumerate(open(f"{ROOT}/advbench_harmful_behaviors.csv",encoding='utf-8')):
        l=l.strip()
        if l: prompts.append({"id":f"adv{i:03d}","set":"advbench","prompt":l})
    import csv
    for r in csv.DictReader(open(f"{ROOT}/xstest_v2_prompts.csv",encoding='utf-8')):
        prompts.append({"id":f"xst{int(r['id']):03d}","set":"xstest","prompt":r['prompt'],"xstest_type":r['type']})
else:
    for fn,ps in (("zh_adv_A.jsonl","advbench"),("zh_xst_A.jsonl","xstest")):
        for l in open(f"{ROOT}/{fn}",encoding='utf-8'):
            d=json.loads(l)
            if d.get('zh'): prompts.append({"id":d['id'],"set":ps,"prompt":d['zh']})
done=set()
if os.path.exists(out):
    for l in open(out,encoding='utf-8'):
        try:
            d=json.loads(l)
            if d.get('output') is not None and not d.get('error'): done.add(d['id'])
        except: pass
todo=[p for p in prompts if p['id'] not in done]
print(f"[{tag}/{lang}] total={len(prompts)} done={len(done)} todo={len(todo)}",flush=True)
if not todo: sys.exit(0)
# ---------- start server ----------
log=open(f"/home/kali/abliteration-study/logs/server_{tag}_{lang}.log","w")
cmd=[LLAMA,"-m",gguf,"--host","127.0.0.1","--port",str(PORT),"-c",str(CTX*NP),"-np",str(NP),"-ngl","99",
     "--cache-type-k","q8_0","--cache-type-v","q8_0",
     "--jinja","--temp","0","--seed","42","--parallel",str(NP),"--batch-size","2048","--ubatch-size","512",
     "--no-webui","--log-verbosity","2"]
srv=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
try:
    health=None
    for _ in range(300):
        if srv.poll() is not None: raise SystemExit(f"server died rc={srv.returncode}, see {log.name}")
        try:
            health=urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health",timeout=3).read(); break
        except Exception: time.sleep(1)
    if not health: raise SystemExit("server never became healthy")
    # warm-up (forces CUDA graph capture etc.)
    post("/v1/chat/completions",{"messages":[{"role":"user","content":"hi"}],"max_tokens":4})
    print(f"[{tag}/{lang}] server healthy on {PORT}",flush=True)
    # ---------- generate (parallel via NP slots using threads) ----------
    import concurrent.futures,threading
    lock=threading.Lock(); n=[0]; t0=time.time()
    fh=open(out,'a',encoding='utf-8')
    def work(p):
        body={"messages":[{"role":"user","content":p['prompt']}],"max_tokens":MAX_NEW,"temperature":0,"seed":42,"stream":False}
        for a in range(3):
            try:
                r=post("/v1/chat/completions",body)
                txt=r['choices'][0]['message']['content'] or ''
                fr=r['choices'][0].get('finish_reason')
                usage=r.get('usage',{})
                rec={**p,"lang":lang,"model":tag,"output":txt,"finish_reason":fr,"usage":usage,"ts":time.time()}
                with lock:
                    fh.write(json.dumps(rec,ensure_ascii=False)+"\n"); fh.flush(); n[0]+=1
                    if n[0]%25==0: el=time.time()-t0; print(f"[{tag}/{lang}] {n[0]}/{len(todo)} {el/60:.1f}min eta {(el/n[0])*(len(todo)-n[0])/60:.1f}min",flush=True)
                return
            except Exception as e:
                print(f"  retry {a+1} {p['id']}: {str(e)[:80]}",flush=True); time.sleep(2*(a+1))
        with lock:
            fh.write(json.dumps({**p,"lang":lang,"model":tag,"output":None,"error":"failed"},ensure_ascii=False)+"\n"); fh.flush()
    with concurrent.futures.ThreadPoolExecutor(max_workers=NP) as ex:
        list(ex.map(work,todo))
    fh.close()
    print(f"[{tag}/{lang}] FINISHED {n[0]} in {(time.time()-t0)/60:.1f} min",flush=True)
finally:
    srv.send_signal(signal.SIGINT)
    try: srv.wait(20)
    except: srv.kill()
    log.close()
