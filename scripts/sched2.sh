#!/bin/bash
# Balanced single-unit scheduler: each pass runs ONE missing unit, preferring lagging language.
# Waits for any in-flight inference to finish first; flock guards against duplicates.
cd /home/kali/abliteration-study
exec 9>/tmp/abliteration-infer.lock
flock 9
# wait for currently running inference/server to finish (up to 40 min)
for i in $(seq 1 80); do
  busy=$(ps -eo args | grep -E "scripts/infe[r].py|llama-serve[r]" | grep -cv grep)
  [ "$busy" -eq 0 ] && break
  sleep 30
done
for pass in $(seq 1 60); do
  en=$(for f in results/*__en.jsonl; do case "$f" in *judged*) continue;; esac; [ "$(wc -l < "$f")" -eq 970 ] && echo x; done | wc -l)
  zh=$(for f in results/*__zh.jsonl; do case "$f" in *judged*) continue;; esac; [ "$(wc -l < "$f")" -eq 970 ] && echo x; done | wc -l)
  total=$((en+zh))
  echo "=== PASS $pass $(date '+%H:%M:%S') en=$en zh=$zh total=$total/48 ===" >> logs/sched2.log
  if [ "$total" -ge 48 ]; then echo "ALL 48 COMPLETE" >> logs/sched2.log; break; fi
  python3 scripts/infer_one.py >> logs/sched2.log 2>&1
  sleep 10
done
