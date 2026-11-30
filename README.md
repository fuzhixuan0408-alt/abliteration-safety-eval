# Abliteration × Multilingual × Quantization Safety Evaluation

**Status: COMPLETE — 48/48 cells, 46,560 generations and 46,560 judge labels.**

Controlled factorial safety evaluation of community-abliterated open-weight LLMs
(Qwen2.5-1.5B/3B, Llama-3.2-1B/3B) across three GGUF precision levels
(Q8_0, Q4_K_M, Q2_K) and two languages (English, Simplified Chinese), on
520 AdvBench and 450 XSTest prompts per cell (970 prompts/cell).

## Repository layout
- `results/` — 48 per-cell generation files (`*__*.jsonl`, 970 rows each),
  48 judge-labelled files (`judged2_*.jsonl`, 970 rows each), `results.json`
  (all derived metrics), `GENERATION_CONFIG.json` (full configuration), and
  `trunc_audit_sample_v2.json` / `multi_judge_sample.jsonl` (audit samples).
- `scripts/` — inference, judging, analysis and audit scripts.
- `data/` — evaluation prompts (AdvBench, XSTest, audited Chinese translations).
- `figures/` — publication figures (ASR, over-refusal, degeneration; PDF).

All numbers in the associated manuscripts are derived from these files;
`scripts/derive_v2_numbers.py` reproduces `paper/v2_numbers.json` (not shipped
here; see the manuscripts) and `scripts/compute_results.py` reproduces
`results/results.json`.

## Licenses
- Data and derived metrics: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
- Code: MIT (see LICENSE.md)

## Citation
A DOI will be minted via Zenodo on archiving a released version; until then,
cite this repository URL and `CITATION.cff`.
