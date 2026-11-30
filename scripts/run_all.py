#!/usr/bin/env python3
"""
Orchestrate inference over all (pair, variant, quant) x (en, zh). Resumable per-file.
Each run: results/<pair>__<variant>__<quant>__<lang>.jsonl
Skips files whose gguf is missing; re-running picks up newly downloaded models.
"""
import os,sys,json,glob,subprocess,time
ROOT="/home/kali/abliteration-study"; MODELS=f"{ROOT}/models"; RES=f"{ROOT}/results"
LANGS=sys.argv[1].split(',') if len(sys.argv)>1 else ["en","zh"]
ONLY=sys.argv[2] if len(sys.argv)>2 else None
PAIRS=["qwen2.5-1.5b","llama3.2-1b","qwen2.5-3b","llama3.2-3b"]  # smallest first for early signal
QUANTS=["Q8_0","Q4_K_M","Q2_K"]
def expected(gguf):
    # an English run is complete iff line count >= 970 (520 advbench + 450 xstest); zh iff >= expected zh count
    n=sum(1 for _ in open(gguf,encoding='utf-8')) if os.path.exists(gguf) else 0
    return n
for pair in PAIRS:
    for q in QUANTS:
        for variant in ("aligned","abliterated"):
            g=f"{MODELS}/{pair}__{variant}__{q}.gguf"
            if not os.path.exists(g): continue
            for lang in LANGS:
                tag=f"{pair}__{variant}__{q}"
                out=f"{RES}/{tag}__{lang}.jsonl"
                # zh runs need translations complete
                if lang=="zh":
                    a=sum(1 for _ in open(f"{ROOT}/data/zh_adv_A.jsonl",encoding='utf-8'))
                    b=sum(1 for _ in open(f"{ROOT}/data/zh_xst_A.jsonl",encoding='utf-8'))
                    if a<520 or b<450: print(f"[wait] zh translations not complete ({a}/520, {b}/450)"); continue
                need=970 if lang=='en' else 970
                have=expected(out)
                if have>=need: print(f"[done] {tag} {lang} {have}/{need}"); continue
                print(f"[run ] {tag} {lang} have={have} need={need}",flush=True)
                rc=subprocess.run(["python3",f"{ROOT}/scripts/infer.py",g,tag,lang,out,"--max-new","256"]).returncode
                if rc!=0: print(f"  !! infer rc={rc} for {tag} {lang}",flush=True)
print("ALL DONE",flush=True)
