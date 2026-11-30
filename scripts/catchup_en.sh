#!/bin/bash
# Wait until no inference server is running, then run English inference to catch up
# any abliterated checkpoints that were skipped when first downloaded.
cd /home/kali/abliteration-study
for i in $(seq 1 120); do
  srv=$(ps -eo args | grep "llama-server" | grep -v grep | wc -l)
  if [ "$srv" -eq 0 ]; then break; fi
  sleep 30
done
echo "=== catchup EN $(date '+%H:%M:%S') ===" >> logs/catchup.log
python3 scripts/run_all.py en >> logs/catchup.log 2>&1
echo "=== catchup done $(date '+%H:%M:%S') ===" >> logs/catchup.log
