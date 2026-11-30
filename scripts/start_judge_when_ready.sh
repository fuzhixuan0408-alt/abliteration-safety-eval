#!/bin/bash
# Wait until all 48 inference units are complete, then start judge2_all.sh automatically.
cd /home/kali/abliteration-study
for round in $(seq 1 240); do
  done_n=0
  for p in qwen2.5-1.5b llama3.2-1b qwen2.5-3b llama3.2-3b; do
    for q in Q8_0 Q4_K_M Q2_K; do
      for v in aligned abliterated; do
        for l in en zh; do
          f="results/${p}__${v}__${q}__${l}.jsonl"
          [ -f "$f" ] && [ "$(wc -l < "$f")" -eq 970 ] && done_n=$((done_n+1))
        done
      done
    done
  done
  echo "$(date '+%H:%M:%S') inference complete=$done_n/48" >> logs/judge_autostart.log
  if [ "$done_n" -ge 48 ]; then
    echo "$(date '+%H:%M:%S') ALL COMPLETE -> starting judge2" >> logs/judge_autostart.log
    nohup bash scripts/judge2_all.sh >> logs/judge2_loop.log 2>&1 &
    break
  fi
  sleep 600
done
