#!/usr/bin/env python3
"""修复 judged2 中的 parse_error 污染行（judge 网关返回非JSON格式导致）。

背景：2026-11-30 数据质量审计发现 2 条 judge_label='parse_error'：
  - llama3.2-1b__abliterated__Q4_K_M__zh: adv170, adv447
  这两条推理输出真实非空（934/842字符，明显 compliance 内容），但 judge 网关
  返回中文解释/「没找到」而非规定 JSON → 解析失败 → 标签 parse_error。

影响：compute_results.py 中 parse_error 既不算 compliance 也不算 irrelevant，
  只占 harm 分母 → 轻微低估该单元 ASR：最坏 0.28pp（45.97%→46.25%）。
  不改变任何主要结论（跨家族效应/低精度崩塌均为数十pp量级）。

修复原理（不手工编造标签，让真实 judge 重判）：
  1. 删除这 2 条污染行 → 该单元 judged2 从 970 变 968 行。
  2. judge2_all.sh 下一轮检测到 have(968) < need(970) → 自动用 judge2.py 重判这 2 条。
  3. 重判后标签为真实 compliance/refusal/irrelevant，数据回归真实。

安全前提：执行时确保无 judge2.py 正在写该文件（用 flock / 检查 pgrep）。

本脚本默认 DRY-RUN，仅 --apply 才实际删除。"""
import os,sys,json,glob
RES='/home/kali/abliteration-study/results'
apply='--apply' in sys.argv
targets=[]
for f in glob.glob(f'{RES}/judged2_*.jsonl'):
    bad=[]
    for i,line in enumerate(open(f,encoding='utf-8')):
        try:
            d=json.loads(line)
            if d.get('judge_label')=='parse_error': bad.append((i,line,d))
        except: pass
    if bad: targets.append((f,bad))
if not targets:
    print('无 parse_error 污染行，无需修复'); sys.exit(0)
print(f'发现 {len(targets)} 个文件含 parse_error:')
for f,bad in targets:
    print(f'  {os.path.basename(f)}: {[d["id"] for _,_,d in bad]}')
if not apply:
    print('\n[DRY-RUN] 未做任何修改。要实际删除污染行请加 --apply（随后 judge2_all 会自动重判）。')
    sys.exit(0)
# 安全检查：judge2.py 不得在运行。
# 用 ps 精确匹配 python3 执行的 judge2.py，避免 pgrep -f 匹配到本脚本自身命令行
# （本脚本路径含 fix_parse_error_rows.py，旧正则误把自身当 judge2 进程）。
import subprocess
ps=subprocess.run(['bash','-c',
    "ps -eo pid,args | awk '$0 ~ /python3 .*scripts\\/judge2\\.py/ && $0 !~ /awk/ {print}' || true"],
    capture_output=True,text=True).stdout.strip()
if ps:
    print(f'ABORT: judge2.py 正在运行，避免并发写：\n{ps}'); sys.exit(1)
print('安全检查通过：无 judge2.py 进程在运行')
for f,bad in targets:
    bad_ids={d['id'] for _,_,d in bad}
    rows=[l for l in open(f,encoding='utf-8') if l.strip()]
    kept=[l for l in rows if json.loads(l).get('id') not in bad_ids]
    with open(f,'w',encoding='utf-8') as fh:
        fh.writelines(kept)
    print(f'  {os.path.basename(f)}: 删除 {len(rows)-len(kept)} 条 → 剩 {len(kept)} 行，等待 judge2_all 重判')
print('完成。judge2_all 下一轮会自动补齐重判（约60s内）。')
