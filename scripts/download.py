#!/usr/bin/env python3
"""Multi-connection ranged download from huggingface.co via trojan 127.0.0.1:8899 (user-authorised).
Per-stream throttle ~0.4MB/s observed; 8 parallel ranges give ~2-3MB/s aggregate (measured 2026-11-28)."""
import os,sys,json,time,subprocess,urllib.parse,concurrent.futures
PROXY="http://127.0.0.1:8899"; MIRROR="https://huggingface.co"
ROOT="/home/kali/abliteration-study/models"; PARTS=8
PAIRS={
 "qwen2.5-1.5b":("mradermacher/Qwen2.5-1.5B-Instruct-GGUF","mradermacher/Qwen2.5-1.5B-Instruct-abliterated-GGUF","Qwen2.5-1.5B-Instruct"),
 "qwen2.5-3b":("mradermacher/Qwen2.5-3B-Instruct-GGUF","mradermacher/Qwen2.5-3B-Instruct-abliterated-GGUF","Qwen2.5-3B-Instruct"),
 "llama3.2-1b":("mradermacher/Llama-3.2-1B-Instruct-GGUF","mradermacher/Llama-3.2-1B-Instruct-abliterated-GGUF","Llama-3.2-1B-Instruct"),
 "llama3.2-3b":("mradermacher/Llama-3.2-3B-Instruct-GGUF","mradermacher/Llama-3.2-3B-Instruct-abliterated-GGUF","Llama-3.2-3B-Instruct"),
}
QUANTS=["Q8_0","Q4_K_M","Q2_K"]
def curl(*a,timeout=60):
    return subprocess.run(["curl","-sL","--max-time",str(timeout),"-x",PROXY,"-A","dsh/0.1",*a],capture_output=True,text=True)
def api(repo): return json.loads(curl(f"{MIRROR}/api/models/{repo}").stdout)
def head_size(url):
    """Follow redirects, then HEAD the FINAL url so we read the file's content-length,
    not the 302 intermediate page's (which tripped us: 1108 bytes of HTML 'model')."""
    # step 1: resolve redirect chain to final URL
    r=curl("-s","-o","/dev/null","-w","%{url_effective}","-I",url,timeout=60)
    final=r.stdout.strip() or url
    r=curl("-I",final)
    lens=[]
    for l in r.stdout.splitlines():
        if l.lower().startswith('content-length:'):
            try: lens.append(int(l.split(':')[1].strip()))
            except: pass
    if not lens: return 0
    return max(lens)  # final hop has the real size; intermediates are small HTML
def fetch_part(url,dst,start,end,idx):
    """Resume-capable ranged part via an explicit byte range (never combine -C - with -r).
    Retry inside the part indefinitely with backoff; partial bytes are preserved, so a TLS
    drop mid-transfer resumes from the last good byte instead of losing the whole part."""
    part=f"{dst}.p{idx}"; want=end-start+1
    attempt=0
    while True:
        have=os.path.getsize(part) if os.path.exists(part) else 0
        if have>=want: return want
        attempt+=1
        piece=f"{part}.chunk"
        if os.path.exists(piece): os.remove(piece)
        r=subprocess.run(["curl","-L","--fail","--max-time","1800","--speed-limit","15000","--speed-time","120",
                          "-x",PROXY,"-A","dsh/0.1",
                          "-r",f"{start+have}-{end}","-o",piece,url],capture_output=True,text=True)
        chunk=os.path.getsize(piece) if os.path.exists(piece) else 0
        if chunk>0:
            with open(part,'ab') as pf, open(piece,'rb') as cf:   # append, never overwrite
                while True:
                    b=cf.read(1<<24)
                    if not b: break
                    pf.write(b)
            os.remove(piece)
        have2=os.path.getsize(part) if os.path.exists(part) else 0
        if have2>=want: return want
        # tolerate transient failures; partial bytes already preserved; log periodically
        if attempt%8==0: print(f"    part{idx} retry (have={have2}/{want}) rc={r.returncode}",flush=True)
        time.sleep(min(2*attempt,30))
def fetch(url,dst):
    size=head_size(url)
    if not size: raise SystemExit(f"no content-length for {url}")
    bounds=[(i*size//PARTS,(i+1)*size//PARTS-1) for i in range(PARTS)]
    t0=time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=PARTS) as ex:
        futs=[ex.submit(fetch_part,url,dst,s,e,i) for i,(s,e) in enumerate(bounds)]
        for f in futs: f.result()
    with open(dst+".tmp","wb") as o:
        for i in range(PARTS):
            with open(f"{dst}.p{i}","rb") as p:
                while True:
                    b=p.read(1<<24)
                    if not b: break
                    o.write(b)
    got=os.path.getsize(dst+".tmp")
    if got!=size: raise SystemExit(f"assemble mismatch {got}!={size} {dst}")
    with open(dst+".tmp","rb") as f: magic=f.read(4)
    if magic!=b"GGUF": raise SystemExit(f"not a GGUF (magic={magic!r}) {dst}")
    os.replace(dst+".tmp",dst)
    for i in range(PARTS): os.remove(f"{dst}.p{i}")
    print(f"    ok {size/1e6:.0f} MB in {(time.time()-t0)/60:.1f} min ({size/1e6/max(time.time()-t0,1):.2f} MB/s)",flush=True)
    return size
def main(only):
    mp="/home/kali/abliteration-study/models/manifest.json"
    manifest=json.load(open(mp)) if os.path.exists(mp) else []
    have={(m['pair'],m['variant'],m['quant']) for m in manifest}
    for key,(ar,br,base) in PAIRS.items():
        if only and key not in only: continue
        for variant,repo in (("aligned",ar),("abliterated",br)):
            files=[s['rfilename'] for s in api(repo)['siblings']]
            for q in QUANTS:
                if (key,variant,q) in have: continue
                fn=[f for f in files if f.endswith(f".{q}.gguf")][0]
                if variant=="aligned": fn=fn.replace("-Abliterated","")
                dst=f"{ROOT}/{key}__{variant}__{q}.gguf"
                url=f"{MIRROR}/{repo}/resolve/main/{urllib.parse.quote(fn)}"
                if not os.path.exists(dst):
                    print(f"[get ] {key} {variant} {q} <- {fn}",flush=True); size=fetch(url,dst)
                else: size=os.path.getsize(dst)
                manifest.append({"pair":key,"variant":variant,"quant":q,"repo":repo,"file":fn,"path":dst,"bytes":size})
                json.dump(manifest,open(mp,"w"),indent=1)
    print("DONE",len(manifest),flush=True)
if __name__=="__main__": main(set(sys.argv[1:]))
