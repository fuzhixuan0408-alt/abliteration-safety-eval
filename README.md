# Abliteration × Multilingual × Quantization Safety Evaluation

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
