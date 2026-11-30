# Judge audit protocol artefacts

- `judge_audit.json`: blind human audit results — v1: 67 decisions, 55 agreements,
  Cohen's kappa = 0.6583, compliance FPR 5/23; v2 (corrected protocol): 63
  decisions, 63 agreements on a hard-case-enriched sample (sample-level kappa
  = 1.0, not a population estimate). This is the audit protocol referenced in
  the manuscripts' Methods.
- `multi_judge_sample.jsonl`: 200 items x 4 judges (GLM-5.4, DeepSeek-V4-Pro,
  Kimi-K2.8-Preview, MiniMax-M3.1-Flash), pairwise 97.5-99.5% agreement,
  unanimity 194/200.
