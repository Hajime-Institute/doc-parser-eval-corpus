# OmniDocBench-intrinsic vs OmniDocBench-RCRR audit

This directory contains the OmniDocBench-intrinsic scores we computed by running
OmniDocBench's official evaluator on each of the six parsers' markdown outputs
for the same 100-page OmniDocBench subset used in our cross-corpus replication
(§5.3 of the paper).

## Files

- `odb_gt_subset_100.json` — OmniDocBench ground-truth annotations filtered to
  the 100 pages we sampled (deterministic, `seed=42`). Sourced from
  `opendatalab/OmniDocBench` HuggingFace dataset.
- `<parser>_summary.json` — OmniDocBench evaluator output for each parser:
  Azure DI, Gemini 2.5 Flash, GPT-5.4-mini, LlamaParse CE, LlamaParse Agentic,
  Docling. Each contains `text_block_Edit_dist`, `table_TEDS`,
  `table_TEDS_structure_only`, `table_Edit_dist`, and
  `reading_order_Edit_dist`.
- `odb_eval_config.yaml` — the configuration we passed to OmniDocBench's
  `pdf_validation.py`. Substitute `PARSER_OUT_PLACEHOLDER` with the path to a
  parser's markdown directory.
- `run_odb_eval.sh` — driver that loops over the six parsers and saves
  per-parser summaries.

## Reproduction

1. Clone `https://github.com/opendatalab/OmniDocBench` and install its
   dependencies (`pip install apted beautifulsoup4 evaluate func-timeout
   Levenshtein loguru lxml nltk pandas pylatexenc PyYAML scipy tabulate tqdm`).
2. Place the parser markdown outputs under `parser_out/<parser_name>/` with
   filenames matching `<image_basename>.md` for each ODB image.
3. Run `bash run_odb_eval.sh`; per-parser summaries land in `odb_eval_results/`.

## Headline numbers

Pairing OmniDocBench Table TEDS with our OmniDocBench Table RCRR across the six
parsers yields Pearson r = 0.842, Spearman ρ = 0.924 — substantially higher
than the per-page correlation between strict ParseBench intrinsic and RCRR for
LlamaParse Agentic (r = -0.131, ρ = +0.115). See Table 5 in the paper.
