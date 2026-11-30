#!/bin/bash
# Watch for 48/48 inference+judged2, then auto-run finalize steps [0]-[6]
# (all machine-doable: numbers, tables, figures). Stops before the manual checkpoint.
# Safe to run repeatedly; waits for pipeline completion then exits after one successful prep.
cd /home/kali/abliteration-study
LOG=logs/auto_finalize_prep.log
# DISABLE GUARD (2026-11-30, DSH): user paused paper writing; experiment data collection continues.
# When this marker exists, do NOT rebuild paper artifacts. Inference/judging (sched2/judge2_all) are untouched.
if [ -f NO_PAPER_AUTOBUILD ]; then
  echo "$(date '+%F %H:%M:%S') NO_PAPER_AUTOBUILD present -> auto_finalize disabled, exiting" >> "$LOG"
  exit 0
fi
echo "$(date '+%F %H:%M:%S') auto_finalize_prep watching..." >> "$LOG"
while true; do
  [ -f NO_PAPER_AUTOBUILD ] && { echo "$(date '+%F %H:%M:%S') NO_PAPER_AUTOBUILD appeared -> exiting" >> "$LOG"; exit 0; }
  inf=0; jd=0
  for p in qwen2.5-1.5b llama3.2-1b qwen2.5-3b llama3.2-3b; do
    for q in Q8_0 Q4_K_M Q2_K; do
      for v in aligned abliterated; do
        for l in en zh; do
          f="results/${p}__${v}__${q}__${l}.jsonl"
          [ -f "$f" ] && [ "$(wc -l < "$f")" -eq 970 ] && inf=$((inf+1))
          g="results/judged2_${p}__${v}__${q}__${l}.jsonl"
          [ -f "$g" ] && [ "$(wc -l < "$g")" -eq 970 ] && jd=$((jd+1))
        done
      done
    done
  done
  if [ "$inf" -ge 48 ] && [ "$jd" -ge 48 ]; then
    echo "$(date '+%F %H:%M:%S') 48/48 reached (inf=$inf jd=$jd), running prep steps" >> "$LOG"
    # wait for any active inference/judge to fully stop before mutating data
    for w in $(seq 1 60); do
      busy=$(ps -eo args | grep -E "scripts/infer.py|scripts/judge2.py|scripts/sched2.sh" | grep -vc grep)
      [ "$busy" -eq 0 ] && break
      sleep 30
    done
    busy=$(ps -eo args | grep -E "scripts/infer.py|scripts/judge2.py|scripts/sched2.sh" | grep -vc grep)
    if [ "$busy" -gt 0 ]; then
      echo "$(date '+%F %H:%M:%S') WARN: still $busy active infer/judge/sched2 procs after wait; retry_bad_rows may ABORT. Waiting another 10 min." >> "$LOG"
      sleep 600
    fi
    python3 scripts/retry_bad_rows.py >> "$LOG" 2>&1
    # retry_bad_rows drops stale judged2 rows for re-judging. At 48/48 both judge2_all and
    # autostart have exited, so NOBODY would re-judge the dropped rows -> deadlock.
    # Explicitly launch one judge2_all pass if judged2 is now incomplete.
    jd2=0
    for g in results/judged2_*.jsonl; do [ "$(wc -l < "$g")" -eq 970 ] && jd2=$((jd2+1)); done
    if [ "$jd2" -lt 48 ]; then
      echo "$(date '+%F %H:%M:%S') judged2=$jd2/48 after retry; launching judge2_all in background to refill" >> "$LOG"
      nohup bash scripts/judge2_all.sh >> "$LOG" 2>&1 &
      # wait for the refiller to reach 48/48, then stop it so it cannot block later steps
      for w in $(seq 1 30); do
        jd3=0
        for g in results/judged2_*.jsonl; do [ "$(wc -l < "$g")" -eq 970 ] && jd3=$((jd3+1)); done
        [ "$jd3" -ge 48 ] && break
        sleep 20
      done
      jp=$(ps -eo pid,args | awk '$2=="bash" && $3=="scripts/judge2_all.sh" {print $1}')
      [ -n "$jp" ] && kill $jp 2>/dev/null
      echo "$(date '+%F %H:%M:%S') judged2 refill done, judge2_all stopped" >> "$LOG"
    fi
    # wait judged2 complete (belt-and-braces)
    for w in $(seq 1 30); do
      jd2=0
      for g in results/judged2_*.jsonl; do [ "$(wc -l < "$g")" -eq 970 ] && jd2=$((jd2+1)); done
      [ "$jd2" -ge 48 ] && break
      sleep 30
    done
    python3 scripts/compute_results.py >> "$LOG" 2>&1
    python3 scripts/make_paired_test_table.py >> "$LOG" 2>&1
    python3 scripts/regen_core_argument.py >> "$LOG" 2>&1
    python3 scripts/sync_cross_model.py >> "$LOG" 2>&1
    python3 scripts/make_summary_table.py >> "$LOG" 2>&1
    python3 scripts/degeneration.py >> "$LOG" 2>&1
    python3 scripts/make_figures.py >> "$LOG" 2>&1
    # Also rebuild all downstream artifacts (idempotent) so the repo never sits in a
    # half-updated state (new results.json/figures with a stale manuscript/package).
    python3 scripts/assemble_paper.py >> "$LOG" 2>&1
    python3 scripts/assemble_paper2.py >> "$LOG" 2>&1
    python3 scripts/package_for_overleaf.py >> "$LOG" 2>&1
    python3 scripts/check_tex_structure.py >> "$LOG" 2>&1
    python3 scripts/final_check.py >> "$LOG" 2>&1
    python3 scripts/final_check2.py >> "$LOG" 2>&1
    echo "$(date '+%F %H:%M:%S') PREP DONE (all artifacts rebuilt). Next: update 2 manual fragments + placeholders, then re-run assemble/package." >> "$LOG"
    touch /tmp/auto_finalize_prep.done
    break
  fi
  sleep 300
done
