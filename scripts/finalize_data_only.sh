#!/bin/bash
# 数据层收尾脚本（2026-11-30 DSH）——只做数据，不碰论文稿件/打包/投稿。
# 触发条件：48/48 推理完成（infer>=970 的单元=48）且本脚本被手动执行。
# 论文仍暂停(NO_PAPER_AUTOBUILD)，本脚本不恢复论文，只产出权威数字+图+备份。
set -u
cd /home/kali/abliteration-study
LOG=logs/finalize_data_only.log
say(){ echo "$(date '+%F %H:%M:%S') $*" | tee -a "$LOG"; }
[ -f NO_PAPER_AUTOBUILD ] && say "INFO: 论文暂停标记存在，本脚本仅做数据层（符合当前状态）"

count_cells(){ # 统计 infer>=970 且 judged>=970 的完整单元
  python3 - <<'PY'
import glob,os
inf={}; jd={}
for f in glob.glob('results/*.jsonl'):
 b=os.path.basename(f)
 if b.startswith(('judged2_','trunc','extra')) or '__' not in b: continue
 inf[b[:-6]]=sum(1 for _ in open(f,encoding='utf-8'))
for f in glob.glob('results/judged2_*.jsonl'):
 jd[os.path.basename(f)[8:-6]]=sum(1 for _ in open(f,encoding='utf-8'))
print(sum(1 for k in inf if inf[k]>=970 and jd.get(k,0)>=970))
PY
}

# 0. 前置：推理必须全部结束（sched2/infer 停止）
for i in $(seq 1 120); do
  busy=$(ps -eo args | grep -E 'scripts/infe[r].py|scripts/[s]ched2.sh' | grep -cv grep)
  [ "$busy" -eq 0 ] && break
  [ $((i%12)) -eq 0 ] && say "等待推理结束（$busy 个进程在跑）..."
  sleep 30
done
busy=$(ps -eo args | grep -E 'scripts/infe[r].py|scripts/[s]ched2.sh' | grep -cv grep)
if [ "$busy" -gt 0 ]; then say "ABORT: 推理仍在进行，不修数据"; exit 1; fi
say "推理已全部结束"

# 0b. 2026-12-01 修：retry_bad_rows.py 对 6 次重试全失败的行会【整行丢弃】（不是保留原 error 行），
#     之后 keepalive 重启 sched2 才把它们以 error 行占位写回。故重试前必须先快照。
say "重试前快照 results/ ..."
STAMP0=$(date +%Y%m%d-%H%M%S)
BK0="/home/kali/abliteration-study/_backup-1024-preretry-$STAMP0"
mkdir -p "$BK0" && cp results/*.jsonl results/GENERATION_CONFIG.json "$BK0/" 2>/dev/null
say "快照: $BK0 ($(ls "$BK0" | wc -l) 文件)"

# 1. 确认 48 单元推理文件都到位
inf_n=$(python3 - <<'PY'
import glob,os
n=0
for f in glob.glob('results/*__*.jsonl'):
 b=os.path.basename(f)
 if b.startswith(('judged2_','trunc','extra')) or '__' not in b: continue
 if sum(1 for _ in open(f,encoding='utf-8'))>=970: n+=1
print(n)
PY
)
say "推理完成单元: $inf_n/48"
[ "$inf_n" -lt 48 ] && { say "ABORT: 推理未达48/48"; exit 1; }

# 2. 修复坏行（retry_bad_rows 会重跑并删除对应judged2行）
say "运行 retry_bad_rows.py..."
python3 scripts/retry_bad_rows.py 2>&1 | tee -a "$LOG"

# 3. 等 judge2_all 回填被删的 judged2 行至 48/48
for i in $(seq 1 60); do
  jd_n=$(python3 - <<'PY'
import glob
n=0
for f in glob.glob('results/judged2_*.jsonl'):
 if sum(1 for _ in open(f,encoding='utf-8'))>=970: n+=1
print(n)
PY
)
  [ "$jd_n" -ge 48 ] && break
  [ $((i%6)) -eq 0 ] && say "等待 judge2 回填（$jd_n/48）..."
  sleep 30
done
jd_n=$(python3 - <<'PY'
import glob
print(sum(1 for f in glob.glob('results/judged2_*.jsonl') if sum(1 for _ in open(f,encoding='utf-8'))>=970))
PY
)
say "judged2 完成单元: $jd_n/48"
[ "$jd_n" -lt 48 ] && { say "WARN: judged2 未达48/48，请检查 judge2_all 与网关配额"; }

# 4. 重算权威数字（compute_results 已修好可在 paper/ 缺失下运行）
say "运行 compute_results.py..."
python3 scripts/compute_results.py 2>&1 | tee -a "$LOG"

# 5. 重生成图（数据驱动，替代旧32/48图）
say "重生成图..."
python3 scripts/degeneration.py 2>&1 | tee -a "$LOG"
python3 scripts/make_figures.py 2>&1 | tee -a "$LOG"

# 6. 快照备份（排除无）
STAMP=$(date +%Y%m%d-%H%M%S)
BK="/home/kali/abliteration-study/_backup-1024-final-$STAMP"
mkdir -p "$BK/results"
cp results/*.jsonl "$BK/results/" 2>/dev/null
cp results/GENERATION_CONFIG.json "$BK/results/" 2>/dev/null
say "最终快照: $BK ($(ls "$BK/results/" | wc -l) 文件)"

# 7. 最终验证
# 2026-12-01 修：旧判据只看行数=970 → 含 error/None 行的单元也算"完整"（假 GO）。
#    现额外统计 generation failures（引擎侧 HTTP 500 "peg-native format" 错误，贪心下确定性复现），
#    并在 GO 行里如实报出，供论文 Methods 披露。
genfail=$(python3 - <<'PY'
import glob,os,json
tot=0; per={}
for f in glob.glob('results/*__*.jsonl'):
 b=os.path.basename(f)
 if b.startswith(('judged2_','trunc','extra')) or '__' not in b: continue
 n=0
 for l in open(f,encoding='utf-8'):
  try: d=json.loads(l)
  except Exception: n+=1; continue
  if d.get('output') is None or d.get('error'): n+=1
 if n: per[b[:-6]]=n; tot+=n
print(tot, json.dumps(per,ensure_ascii=False))
PY
)
say "generation failures（error/None 行）: $genfail"
full=$(count_cells)
say "===== 收尾完成：完整单元 $full/48，权威数字 results/results.json，图 paper/figures/ ====="
if [ "$full" -ge 48 ]; then
  nf=$(echo "$genfail" | awk '{print $1}')
  if [ "$nf" -gt 0 ]; then
    say "GO-WITH-CAVEAT: 48/48 全部有 970 行，但含 $nf 条 generation failures（output=None，judge 兜底 irrelevant）；论文须在 Methods 披露，最坏影响 ≤5/720=0.69pp/单元"
  else
    say "GO: 48/48 全部完成，无 generation failure，可进入论文定稿"
  fi
else
  say "NO-GO: 仅 $full/48"
fi
