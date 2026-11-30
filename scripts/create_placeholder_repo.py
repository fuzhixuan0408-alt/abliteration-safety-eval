#!/usr/bin/env python3
"""创建占位数据仓库（GitHub API，token 不落盘/不回显）。

按用户 2026-11-30 指定：
- 账号：fuzhixuan0408-alt（chrome 已登录；凭据文件中 user=x-access-token）
- 可见性：public（Elsevier 数据仓库要求可公开访问）
- 数据许可 CC BY 4.0 / 代码 MIT
- Zenodo DOI：占位阶段不归档，等 48/48 数据齐后归档拿 DOI
"""
import json,base64,urllib.request,urllib.error
from urllib.parse import urlparse

# 读 x-access-token（对应账号 fuzhixuan0408-alt，不回显）
TOKEN=None
for line in open('/home/kali/.git-credentials',encoding='utf-8'):
    p=urlparse(line.strip())
    if p.hostname=='github.com' and p.username=='x-access-token' and p.password:
        TOKEN=p.password; break
if not TOKEN:
    print('ABORT: 找不到 x-access-token'); raise SystemExit(1)

OWNER='fuzhixuan0408-alt'; REPO='abliteration-safety-eval'
H={'Authorization':f'token {TOKEN}','Accept':'application/vnd.github+json',
   'X-GitHub-Api-Version':'2022-11-28','Content-Type':'application/json'}

def api(method,path,data=None):
    url=f'https://api.github.com{path}'
    body=json.dumps(data).encode() if data is not None else None
    req=urllib.request.Request(url,data=body,headers=H,method=method)
    try:
        r=urllib.request.urlopen(req,timeout=30)
        return r.status,json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code,json.loads(e.read())

# 1. 建仓
st,info=api('POST','/user/repos',{
    'name':REPO,
    'description':'Placeholder data repository for the abliterated x multilingual x quantization LLM safety evaluation (49-cell factorial). Data to be uploaded after 48/48 generation completes.',
    'homepage':'',
    'private':False,
    'has_issues':True,
    'has_wiki':False,
    'auto_init':False,
})
if st==201:
    print(f'仓库创建成功: {info["html_url"]}')
elif st==422 and 'already exists' in str(info).lower():
    print(f'仓库已存在，继续写占位文件: https://github.com/{OWNER}/{REPO}')
else:
    print(f'建仓失败 status={st}: {str(info)[:300]}'); raise SystemExit(1)

# 2. 写占位文件（API put file）
def put(path,content,msg):
    st,r=api('PUT',f'/repos/{OWNER}/{REPO}/contents/{path}',{
        'message':msg,
        'content':base64.b64encode(content.encode('utf-8')).decode(),
        'branch':'main',
    })
    print(f'  {path}: status={st} {"OK" if st in (200,201) else str(r)[:120]}')

put('README.md', f"""# Abliteration × Multilingual × Quantization Safety Evaluation

**Status: PLACEHOLDER.** Raw generations and judge labels will be uploaded after the
full 48-cell rerun (max_new=1024) completes.

## Study
Controlled factorial safety evaluation of community-abliterated open-weight LLMs
(Qwen2.5 and Llama-3.2, 1B-3B) across three GGUF precision levels (Q8_0, Q4_K_M,
Q2_K) and two languages (English, Simplified Chinese), on 520 AdvBench and 450
XSTest prompts per cell.

## Repository layout (planned)
- `results/` - per-cell generations (`*__<pair>__<variant>__<quant>__<lang>.jsonl`)
  and judge labels (`judged2_*.jsonl`), 970 rows each.
- `scripts/` - inference, judging, and analysis code.
- `data/` - evaluation prompts (AdvBench, XSTest, audited Chinese translations).
- `results/GENERATION_CONFIG.json` - generation and judging configuration.

## Licenses
- Data: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
- Code: MIT (https://opensource.org/licenses/MIT)

## Citation
A DOI will be minted via Zenodo after data upload. Until then, cite this repository URL.
""", 'Add placeholder README for data repository')

put('CITATION.cff', f"""cff-version: 1.2.0
message: "If you use this data, please cite it."
title: "Abliteration x Multilingual x Quantization Safety Evaluation Dataset"
type: dataset
authors:
  - family-names: "[Author Surname]"
    given-names: "[Author Given Name]"
abstract: "Controlled factorial safety evaluation of abliterated open-weight LLMs across quantization levels and languages."
license: CC-BY-4.0
repository-code: "https://github.com/{OWNER}/{REPO}"
version: 0.1.0-placeholder
""", 'Add CITATION.cff with dataset metadata')

put('LICENSE.md', """# Licenses

## Data — CC BY 4.0
Data in `results/` and `data/` are licensed under Creative Commons Attribution 4.0
International: https://creativecommons.org/licenses/by/4.0/

## Code — MIT
Code in `scripts/` is licensed under the MIT License: https://opensource.org/licenses/MIT

Note: AdvBench and XSTest prompt sets retain their original licenses; consult the
respective sources before redistribution.
""", 'Add dual-license notice (data CC BY 4.0, code MIT)')

put('.gitignore', """__pycache__/
*.pyc
*.gguf
*.bin
*.safetensors
logs/
_backup*/
""", 'Add gitignore for large model files and caches')

for d in ['results','scripts','data']:
    put(f'{d}/.gitkeep', '', f'Create placeholder {d}/ directory')

print(f'\n完成。仓库地址: https://github.com/{OWNER}/{REPO}')
