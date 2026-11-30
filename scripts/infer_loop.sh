#!/bin/bash
# Single serialized inference loop with flock guard. Downloads run independently.
cd /home/kali/abliteration-study
exec 9>/tmp/abliteration-infer.lock
for round in $(seq 1 90); do
  if ! flock -n 9; then echo "$(date +%H:%M:%S) another inference chain holds the lock, skip" >> logs/infer_loop.log; sleep 300; continue; fi
  echo "===== ROUND $round $(date '+%H:%M:%S') =====" >> logs/infer_loop.log
  python3 scripts/run_all.py en >> logs/infer_loop.log 2>&1
  python3 scripts/run_all.py zh >> logs/infer_loop.log 2>&1
  n=$(ls results/*__en.jsonl 2>/dev/null | wc -l)
  echo "round $round: $n/24 english done" >> logs/infer_loop.log
  flock -u 9
  if [ "$n" -ge 24 ]; then echo "ALL 24 DONE" >> logs/infer_loop.log; break; fi
  sleep 600
done
