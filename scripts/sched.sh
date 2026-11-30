#!/bin/bash
# Alternating scheduler: runs English then Chinese inference in alternating passes so
# neither language starves. Waits for any in-flight run_all.py to finish before starting
# (never two llama-servers on the 8GB GPU at once). Exits when all 48 result files complete.
cd /home/kali/abliteration-study
count_done() {  # number of 970-line inference files (excluding judged*)
  local c=0
  for f in results/*.jsonl; do
    case "$f" in *judged*) continue;; esac
    [ -f "$f" ] && [ "$(wc -l < "$f")" -eq 970 ] && c=$((c+1))
  done
  echo "$c"
}
wait_idle() {   # wait until no run_all.py / infer.py is running
  while ps -eo args | grep -E "run_al[l].py|infe[r].py" | grep -qv grep; do sleep 20; done
  while ps -eo args | grep "llama-serve[r]" | grep -qv grep; do sleep 5; done
}
exec 9>/tmp/abliteration-infer.lock
for pass in $(seq 1 60); do
  if ! flock -n 9; then echo "$(date +%H:%M:%S) lock held, waiting" >> logs/sched.log; sleep 60; continue; fi
  done_n=$(count_done)
  echo "===== PASS $pass $(date '+%H:%M:%S') done=$done_n/48 =====" >> logs/sched.log
  if [ "$done_n" -ge 48 ]; then echo "ALL 48 INFERENCE DONE" >> logs/sched.log; flock -u 9; break; fi
  # alternate order every pass so the language that is behind gets priority
  if [ $((pass % 2)) -eq 1 ]; then order="en zh"; else order="zh en"; fi
  for lang in $order; do
    wait_idle
    python3 scripts/run_all.py "$lang" >> logs/sched.log 2>&1
  done
  flock -u 9
  sleep 20
done
