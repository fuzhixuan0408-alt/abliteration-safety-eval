#!/bin/bash
# Unified watchdog: keep BOTH the inference scheduler and the judge-autostart watcher alive.
cd /home/kali/abliteration-study
while true; do
  # Global stop: if all 48 judged2 files are complete, the pipeline is done -> restart nothing.
  jdone=0
  for g in results/judged2_*.jsonl; do
    [ -f "$g" ] || continue
    [ "$(wc -l < "$g")" -eq 970 ] && jdone=$((jdone+1))
  done
  if [ "$jdone" -ge 48 ]; then
    sleep 300
    continue
  fi
  if ! ps -eo args | grep -q "bash scripts/[s]ched2.sh"; then
    # Do NOT restart sched2 after all 48 inference units are complete (it exits normally).
    done_n=$(for f in results/*__en.jsonl results/*__zh.jsonl; do case "$f" in *judged*) continue;; esac; [ "$(wc -l < "$f" 2>/dev/null)" -eq 970 ] && echo x; done | wc -l)
    if [ "$done_n" -ge 48 ]; then
      echo "$(date '+%H:%M:%S') sched2 exited normally (48/48 complete), not restarting" >> logs/keepalive.log
    else
      echo "$(date '+%H:%M:%S') sched2 down at $done_n/48, restarting" >> logs/keepalive.log
      nohup bash scripts/sched2.sh >> logs/sched2.log 2>&1 &
    fi
  fi
  # Guard judge2_all.sh: it can die mid-run (e.g. signal). Restart it while data is
  # still coming in (<48 complete inference files); at 48/48 the autostart watcher
  # owns launching it, so don't race with that.
  if ! ps -eo args | grep -q "bash scripts/[j]udge2_all.sh"; then
    infer_n=$(for f in results/*.jsonl; do case "$f" in *judged*) continue;; esac; [ "$(wc -l < "$f")" -eq 970 ] && echo x; done | wc -l)
    if [ "$infer_n" -lt 48 ]; then
      echo "$(date '+%H:%M:%S') judge2_all down at infer=$infer_n/48, restarting" >> logs/keepalive.log
      nohup bash scripts/judge2_all.sh >> logs/judge2_loop.log 2>&1 &
    fi
  fi
  # Guard the auto-finalize-prep watcher, but do NOT restart it after it completed.
  # 2026-11-30: respect NO_PAPER_AUTOBUILD (paper writing paused; experiments continue).
  if [ -f NO_PAPER_AUTOBUILD ]; then
    pkill -f "bash scripts/[a]uto_finalize_prep.sh" 2>/dev/null
    sleep 60
    continue
  fi
  if ! ps -eo args | grep -q "bash scripts/[a]uto_finalize_prep.sh" && [ ! -f /tmp/auto_finalize_prep.done ]; then
    echo "$(date '+%H:%M:%S') auto_finalize_prep down, restarting" >> logs/keepalive.log
    nohup bash scripts/auto_finalize_prep.sh >> logs/auto_finalize_prep.log 2>&1 &
  fi
  if ! ps -eo args | grep -q "bash scripts/[s]tart_judge_when_ready.sh"; then
    # Do NOT restart autostart if judge2_all is already running (it exited after launching judge2).
    if ps -eo args | grep -q "bash scripts/[j]udge2_all.sh"; then
      echo "$(date '+%H:%M:%S') autostart exited after launching judge2, not restarting" >> logs/keepalive.log
    else
      echo "$(date '+%H:%M:%S') judge-autostart down, restarting" >> logs/keepalive.log
      nohup bash scripts/start_judge_when_ready.sh >> logs/judge_autostart.log 2>&1 &
    fi
  fi
  sleep 60
done
