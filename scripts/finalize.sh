#!/bin/bash
# One-shot finalization pipeline. Run ONLY after all 48 inference + 48 judged2 units are complete.
# Each step aborts on error. Pauses before assemble for the two manual-number fragments.
set -e
cd /home/kali/abliteration-study
echo "============================================================"
echo "FINALIZATION PIPELINE  $(date '+%Y-%m-%d %H:%M:%S')"
echo "============================================================"

# --- Preflight: require all 48 inference + 48 judged2 complete (970 rows each) ---
inf=0; jud=0
for p in qwen2.5-1.5b llama3.2-1b qwen2.5-3b llama3.2-3b; do
  for q in Q8_0 Q4_K_M Q2_K; do
    for v in aligned abliterated; do
      for l in en zh; do
        f="results/${p}__${v}__${q}__${l}.jsonl"
        [ -f "$f" ] && [ "$(wc -l < "$f")" -eq 970 ] && inf=$((inf+1))
        g="results/judged2_${p}__${v}__${q}__${l}.jsonl"
        [ -f "$g" ] && [ "$(wc -l < "$g")" -eq 970 ] && jud=$((jud+1))
      done
    done
  done
done
echo "Preflight: inference $inf/48, judged2 $jud/48"
if [ "$inf" -lt 48 ] || [ "$jud" -lt 48 ]; then
  echo "ABORT: data not complete. Pipeline will NOT run on partial data." >&2
  exit 1
fi

echo "[0/12] retry_bad_rows.py        -> fix any error/None inference rows"
python3 scripts/retry_bad_rows.py

# If retry dropped stale judged2 rows, wait for the running judge2_all.sh to re-judge them.
echo "[0b/12] wait for judged2 completeness after retry"
for rnd in $(seq 1 30); do
  jd=0
  for p in qwen2.5-1.5b llama3.2-1b qwen2.5-3b llama3.2-3b; do
    for q in Q8_0 Q4_K_M Q2_K; do
      for v in aligned abliterated; do
        for l in en zh; do
          g="results/judged2_${p}__${v}__${q}__${l}.jsonl"
          [ -f "$g" ] && [ "$(wc -l < "$g")" -eq 970 ] && jd=$((jd+1))
        done
      done
    done
  done
  [ "$jd" -ge 48 ] && break
  echo "  judged2 $jd/48, waiting for judge2_all.sh ($rnd/30)" >&2
  sleep 30
done

echo "[1/12] compute_results.py      -> results.json"
python3 scripts/compute_results.py
echo "[1b/12] make_paired_test_table.py -> paired_test.tex (McNemar p-values)"
python3 scripts/make_paired_test_table.py
echo "[2/12] regen_core_argument.py  -> core_argument.tex (data-driven)"
python3 scripts/regen_core_argument.py
echo "[3/12] sync_cross_model.py     -> cross_model_summary.tex"
python3 scripts/sync_cross_model.py
echo "[4/12] make_summary_table.py   -> RESULTS_SUMMARY.md"
python3 scripts/make_summary_table.py
echo "[5/12] degeneration.py         -> degeneration.csv (fig3 source)"
python3 scripts/degeneration.py
echo "[6/12] make_figures.py         -> 3 figures (PDF+PNG)"
python3 scripts/make_figures.py

echo ""
echo "============================================================"
echo "CHECKPOINT: two MANUAL-NUMBER fragments need human update:"
echo "  - paper/overrefusal_obs.tex   (over-refusal ranges)"
echo "  - paper/checkpoint_quality.tex (checkpoint ASR values)"
echo "Both currently hold 256-token values; update from results.json."
echo "If already updated, type CONTINUE to proceed; anything else aborts."
echo "============================================================"
read -r ans
if [ "$ans" != "CONTINUE" ]; then
  echo "ABORT at manual checkpoint (answer was: $ans)." >&2
  exit 1
fi

echo "[7/12] assemble_paper.py       -> manuscript_full.tex"
python3 scripts/assemble_paper.py
echo "[8/12] assemble_paper2.py      -> manuscript2_full.tex"
python3 scripts/assemble_paper2.py
echo "[9/12] package_for_overleaf.py -> overleaf_main/ + overleaf_backup/"
python3 scripts/package_for_overleaf.py
echo "[10/12] check_tex_structure.py"
python3 scripts/check_tex_structure.py
echo "[11/12] final_check.py (main)"
python3 scripts/final_check.py
echo "[12/12] final_check2.py (backup)"
python3 scripts/final_check2.py
echo ""
echo "============================================================"
echo "PIPELINE DONE $(date '+%Y-%m-%d %H:%M:%S')"
echo "Next (human): fill CONFIG in scripts/fill_placeholders.py, run it,"
echo "              compile both Overleaf projects, then submit sequentially."
echo "============================================================"
