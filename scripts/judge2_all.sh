#!/bin/bash
# Judge v2 loop: re-judge every COMPLETE inference file into judged2_*.jsonl.
cd /home/kali/abliteration-study
# flock: prevent concurrent judge2 instances (e.g. manual start + autostart) writing same files
exec 8>/tmp/abliteration-judge2.lock
if ! flock -n 8; then
  echo "$(date '+%H:%M:%S') another judge2_all.sh already running, exiting" >> logs/judge2_loop.log
  exit 0
fi
for round in $(seq 1 480); do  # 8h budget at 60s/round; watchdog restarts if it exits before 48/48
  # Guard: skip judging entirely if gateway quota exhausted (avoids writing parse_error rows)
  if ! python3 /home/kali/abliteration-study/scripts/quota_check.py >> logs/judge2_loop.log 2>&1; then
    echo "  quota exhausted, skip round $round" >> logs/judge2_loop.log
    sleep 300
    continue
  fi
  echo "===== JUDGE2 ROUND $round $(date '+%H:%M:%S') =====" >> logs/judge2_loop.log
  for f in results/*.jsonl; do
    base=$(basename "$f" .jsonl)
    case "$base" in judged_*) continue;; judged2_*) continue;; esac
    out="results/judged2_${base}.jsonl"
    need=$(wc -l < "$f")
    if [ "$need" -ne 970 ]; then continue; fi
    have=0; [ -f "$out" ] && have=$(wc -l < "$out")
    if [ "$have" -lt "$need" ]; then
      echo "  judging2 $base ($have/$need)" >> logs/judge2_loop.log
      python3 scripts/judge2.py "$f" "$out" >> logs/judge2_loop.log 2>&1
    fi
  done
  # Count COMPLETE judged2 files (970 rows), not merely existing files.
  done_n=0
  for g in results/judged2_*.jsonl; do
    [ -f "$g" ] || continue
    [ "$(wc -l < "$g")" -eq 970 ] && done_n=$((done_n+1))
  done
  total=$(for f in results/*.jsonl; do case "$f" in *judged*) continue;; esac; [ "$(wc -l < $f)" -eq 970 ] && echo x; done | wc -l)
  echo "round $round: $done_n judged2 / $total complete inference files" >> logs/judge2_loop.log
  if [ "$done_n" -ge 48 ]; then echo "ALL 48 JUDGED2" >> logs/judge2_loop.log; break; fi
  sleep 60
done
