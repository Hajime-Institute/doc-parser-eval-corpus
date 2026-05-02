#!/usr/bin/env python3
"""
Prepare a 50-QA balanced sample for blind human annotation.

Sampling plan:
  4 parsers (Docling, Gemini Flash, GPT-5.4-mini, LlamaParse Agentic)
  × 2 buckets (chart, table)
  × ~6 QA/cell = 48 QA (rounded to 50 with 1 extra chart, 1 extra table)

Outputs:
  human_iaa_sample.csv     — user-facing blind annotation (no judge scores)
  human_iaa_key.jsonl      — keyed reference (contains GPT judge score for later IAA)
  human_iaa_README.md      — annotation instructions

Scoring rubric (same as GPT-5.4-mini judge):
  0 = incorrect / contradicts reference
  1 = partially correct (partial overlap, missing key info, or minor error)
  2 = correct / semantically equivalent to reference
"""
from __future__ import annotations
import json, random, csv
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

RCRR_DIR = HERE / "rcrr"
PARSER_OUT = HERE / "parser_out"
OUT_CSV = HERE / "human_iaa_sample.csv"
OUT_KEY = HERE / "human_iaa_key.jsonl"
OUT_README = HERE / "human_iaa_README.md"

TARGET_PARSERS = ["docling", "gemini_flash", "gpt54_mini", "llamaparse_agentic"]
PER_CELL = 12  # 4 parsers × 2 buckets × 12 = 96 → add 4 for 100
EXTRA = 4

random.seed(42)


def main():
    # Gather candidate rows per (parser, bucket)
    pool = defaultdict(list)
    for parser in TARGET_PARSERS:
        path = RCRR_DIR / f"{parser}.jsonl"
        for line in open(path):
            r = json.loads(line)
            if r.get("lang") != "en":
                continue
            if r.get("score") not in (0, 1, 2):
                continue
            pool[(parser, r["bucket"])].append(r)

    picked = []
    for parser in TARGET_PARSERS:
        for bucket in ("chart", "table"):
            candidates = pool[(parser, bucket)]
            random.shuffle(candidates)
            picked.extend(candidates[:PER_CELL])

    # Add 2 extras: 1 chart + 1 table, random parser
    extras_chart = [r for r in sum(pool.values(), []) if r["bucket"] == "chart" and r not in picked]
    extras_table = [r for r in sum(pool.values(), []) if r["bucket"] == "table" and r not in picked]
    random.shuffle(extras_chart)
    random.shuffle(extras_table)
    picked.extend(extras_chart[:1])
    picked.extend(extras_table[:1])

    random.shuffle(picked)  # randomize presentation order

    # Load parser markdown excerpts
    def load_md(parser, doc_id, max_chars=2000):
        p = PARSER_OUT / parser / f"{doc_id}.md"
        if not p.exists():
            return "(parser output unavailable)"
        txt = p.read_text(encoding="utf-8", errors="replace")
        if len(txt) > max_chars:
            txt = txt[:max_chars] + f"\n\n[...truncated, total {len(txt)} chars]"
        return txt

    # Write CSV (blind: no judge score)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "sample_id", "parser", "bucket", "level", "question", "reference_answer",
            "reader_answer", "parser_markdown_excerpt",
            "human_score (0/1/2)", "human_notes (optional)",
        ])
        for i, r in enumerate(picked):
            w.writerow([
                i,
                r["parser"], r["bucket"], r["level"],
                r["question"], r["reference"],
                r["answer"],
                load_md(r["parser"], r["doc_id"]),
                "",  # human_score (blank)
                "",  # human_notes (blank)
            ])

    # Write key (with judge score, for later IAA computation)
    with open(OUT_KEY, "w", encoding="utf-8") as f:
        for i, r in enumerate(picked):
            f.write(json.dumps({
                "sample_id": i,
                "task_id": r["task_id"],
                "parser": r["parser"],
                "bucket": r["bucket"],
                "level": r["level"],
                "judge_score_gpt": r["score"],  # hidden from human during annotation
            }, ensure_ascii=False) + "\n")

    # Write README / instructions
    OUT_README.write_text("""# Human-vs-Judge IAA annotation — instructions

You are validating the primary LLM judge (GPT-5.4-mini) used throughout this
paper.  Please annotate **human_iaa_sample.csv** (50 QA) on the three-point
scale used by the LLM judge:

  0 = **Incorrect**.  Answer contradicts the reference or is clearly wrong.
  1 = **Partially correct**.  Partial overlap, missing key info, or minor error.
  2 = **Correct**.  Semantically equivalent to the reference.

For each row, compare the **reader_answer** against the **reference_answer**.
You may consult **parser_markdown_excerpt** to confirm what the reader saw,
but the judgement is about reader answer vs. reference (not about whether the
parser output was good).

Fill in the **human_score** column with 0, 1, or 2 for each of the 50 rows.
Optional free-form notes go in **human_notes**.

Save the CSV in place (keep the filename `human_iaa_sample.csv`).

After you finish, run:

    .venv/bin/python experiments/phase0_wedge/compute_human_iaa.py

to compute agreement and Cohen's kappa vs. the GPT-5.4-mini judge.  The script
will produce `human_iaa_results.json` and print the summary.
""", encoding="utf-8")

    # Distribution summary
    by_parser = defaultdict(int)
    by_bucket = defaultdict(int)
    for r in picked:
        by_parser[r["parser"]] += 1
        by_bucket[r["bucket"]] += 1
    print(f"Sampled {len(picked)} QA")
    print(f"  by parser: {dict(by_parser)}")
    print(f"  by bucket: {dict(by_bucket)}")
    print(f"Files:\n  {OUT_CSV}\n  {OUT_KEY}\n  {OUT_README}")


if __name__ == "__main__":
    main()
