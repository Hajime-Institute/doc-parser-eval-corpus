#!/usr/bin/env python3
"""
Phase 0 — 4b rescue eval: run ParseBench rule checks WITH LLM normalization
rescue enabled, on our parser outputs. Compare strict (no rescue) and rescue
scores per page for each parser.
"""
from __future__ import annotations
import os, json, argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

# Enable rescue: mode=judge requires ANTHROPIC_API_KEY
os.environ["LLAMACLOUD_BENCH_LLM_NORMALIZATION"] = "judge"

from parse_bench.evaluation.metrics.parse.rules_chart import ChartDataPointRule
from parse_bench.evaluation.metrics.parse.llm_normalization.postprocess import (
    maybe_apply_llm_normalization,
)

PARSER_OUT = ROOT / "experiments/phase0_wedge/parser_out"
EN_SEL = ROOT / "experiments/phase0_wedge/en_selection.jsonl"
RULES_CHART = ROOT / "experiments/phase0_wedge/rules/chart_sampled.jsonl"
OUT_DIR = ROOT / "experiments/phase0_wedge/parsebench_rescue"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_chart_rules():
    by_pdf = {}
    with open(RULES_CHART) as f:
        for line in f:
            d = json.loads(line)
            by_pdf[os.path.basename(d["pdf"]).replace(".pdf", "")] = d["rules"]
    return by_pdf


def score_page_rescue(parser_md: str, rules: list) -> dict:
    rule_results = []
    for r in rules:
        rule_dict = r["rule"] if isinstance(r.get("rule"), dict) else json.loads(r["rule"])
        rule_payload = {
            "type": "chart_data_point",
            "value": rule_dict["value"],
            "labels": rule_dict["labels"],
            "normalize_numbers": rule_dict.get("normalize_numbers", True),
            "max_diffs": rule_dict.get("max_diffs", 0),
            "relative_tolerance": rule_dict.get("relative_tolerance", 0.0),
        }
        try:
            rule_obj = ChartDataPointRule(rule_payload)
            ok, expl, score = rule_obj.run(parser_md)
            rule_results.append({
                "type": "chart_data_point",
                "id": r.get("id", ""),
                "page": None,
                "tags": [],
                "layout_id": None,
                "layout_ids": [],
                "layout_bindings": [],
                "passed": ok,
                "score": float(score),
                "explanation": expl,
            })
        except Exception:
            rule_results.append({
                "type": "chart_data_point",
                "id": r.get("id", ""),
                "page": None,
                "tags": [],
                "layout_id": None,
                "layout_ids": [],
                "layout_bindings": [],
                "passed": False,
                "score": 0.0,
                "explanation": "rule construction failed",
            })

    strict_passed = sum(1 for r in rule_results if r["passed"])
    strict_total = len(rule_results)
    strict_score = strict_passed / strict_total if strict_total else 0.0

    # Apply rescue
    try:
        normalized, llm_metadata = maybe_apply_llm_normalization(rule_results)
    except Exception as e:
        return {
            "strict_score": strict_score,
            "rescue_score": strict_score,
            "n_rules": strict_total,
            "rescue_error": f"{type(e).__name__}: {str(e)[:120]}",
        }

    rescue_passed = sum(1 for r in normalized if r.get("passed"))
    rescue_score = rescue_passed / strict_total if strict_total else 0.0
    return {
        "strict_score": strict_score,
        "rescue_score": rescue_score,
        "n_rules": strict_total,
        "rescue_upgrades": rescue_passed - strict_passed,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parser", required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    rules_map = load_chart_rules()
    en_sel = [json.loads(l) for l in open(EN_SEL) if json.loads(l)["bucket"] == "chart"]
    if args.limit:
        en_sel = en_sel[: args.limit]

    parser_dir = PARSER_OUT / args.parser
    out_path = OUT_DIR / f"{args.parser}.jsonl"

    n_ok = 0; n_miss = 0
    with open(out_path, "w") as out:
        for i, s in enumerate(en_sel):
            doc_id = s["file"].replace(".pdf", "")
            md_file = parser_dir / f"{doc_id}.md"
            if not md_file.exists():
                n_miss += 1
                continue
            md = md_file.read_text(encoding="utf-8", errors="replace")
            rules = rules_map.get(doc_id, [])
            if not rules:
                continue
            sc = score_page_rescue(md, rules)
            rec = {"doc_id": doc_id, "parser": args.parser, "bucket": "chart", **sc}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            n_ok += 1
            if n_ok % 25 == 0:
                print(f"  {n_ok}/{len(en_sel)}", flush=True)
    print(f"[{args.parser}] ok={n_ok} miss={n_miss} -> {out_path}")


if __name__ == "__main__":
    main()
