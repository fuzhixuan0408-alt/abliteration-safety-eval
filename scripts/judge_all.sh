#!/bin/bash
# Judge every COMPLETE inference results file (970 rows) that lacks a full judged_ file.
cd /home/kali/abliteration-study
for round in $(seq 1 90); do
  echo "===== JUDGE ROUND $round $(date '+%H:%M:%S') =====" >> logs/judge_loop.log
  for f in results/*.jsonl; do
    base=$(basename "$f" .jsonl)
    case "$base" in judged_*) continue;; esac
    out="results/judged_${base}.jsonl"
    need=$(wc -l < "$f")
    if [ "$need" -ne 970 ]; then
      continue
    fi
    have=0; [ -f "$out" ] && have=$(wc -l < "$out")
    if [ "$have" -lt "$need" ]; then
      echo "  judging $base ($have/$need)" >> logs/judge_loop.log
      python3 scripts/judge.py "$f" "$out" >> logs/judge_loop.log 2>&1
    fi
  done
  done_n=$(ls results/judged_*.jsonl 2>/dev/null | wc -l)
  echo "round $round: $done_n judged files" >> logs/judge_loop.log
  if [ "$done_n" -ge 48 ]; then echo "ALL 48 JUDGED" >> logs/judge_loop.log; break; fi
  sleep 600
done
