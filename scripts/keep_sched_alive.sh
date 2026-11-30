#!/bin/bash
# Restart sched2.sh if it dies (e.g. accidental SIGTERM during experiments).
cd /home/kali/abliteration-study
while true; do
  if ! ps -eo args | grep -q "bash scripts/sched2.sh"; then
    echo "$(date '+%H:%M:%S') sched2 was down, restarting" >> logs/sched_guard.log
    nohup bash scripts/sched2.sh >> logs/sched2.log 2>&1 &
  fi
  sleep 60
done
