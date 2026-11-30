#!/bin/bash
# Wait for current English run_all.py to finish, then run Chinese inference catch-up.
cd /home/kali/abliteration-study
exec 9>/tmp/abliteration-infer.lock
flock 9
for i in $(seq 1 120); do
  if ! ps -eo args | grep -E "run_al[l].py en" | grep -qv grep; then break; fi
  sleep 30
done
while ps -eo args | grep "llama-serve[r]" | grep -qv grep; do sleep 5; done
echo "=== catchup ZH $(date '+%H:%M:%S') ===" >> logs/catchup_zh.log
python3 scripts/run_all.py zh >> logs/catchup_zh.log 2>&1
echo "=== done $(date '+%H:%M:%S') ===" >> logs/catchup_zh.log
