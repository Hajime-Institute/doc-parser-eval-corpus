#!/usr/bin/env python3
"""
Phase 0 Wedge: run ParseBench rule-based evaluator on our parser outputs for
EN ParseBench pages. Outputs per-page intrinsic score per parser.
"""
from __future__ import annotations
import json, os, sys, argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ParseBench evaluators
from parse_bench.evaluation.metrics.parse.rules_chart import ChartDataPointRule
from parse_bench.evaluation.metrics.parse.table_record_match_metric import TableRecordMatchMetric

PARSER_OUT = ROOT / "experiments/phase0_wedge/parser_out"
EN_SEL = ROOT / "experiments/phase0_wedge/en_selection.jsonl"
RULES_CHART = ROOT / "experiments/phase0_wedge/rules/chart_sampled.jsonl"
RULES_TABLE = ROOT / "experiments/phase0_wedge/rules/table_sampled.jsonl"
OUT_DIR = ROOT / "experiments/phase0_wedge/parsebench_scores"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_rules():
    chart_by_pdf = {}
    table_by_pdf = {}
    with open(RULES_CHART) as f:
        for line in f:
            d = json.loads(line)
            chart_by_pdf[os.path.basename(d["pdf"]).replace(".pdf", "")] = d["rules"]
    with open(RULES_TABLE) as f:
        for line in f:
            d = json.loads(line)
            table_by_pdf[os.path.basename(d["pdf"]).replace(".pdf", "")] = d["rules"]
    return chart_by_pdf, table_by_pdf


def score_chart_page(parser_md: str, rules: list) -> dict:
    passed = 0
    total = 0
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
            ok, _reason, _score = rule_obj.run(parser_md)
            if ok:
                passed += 1
        except Exception:
            pass
        total += 1
    return {"passed": passed, "total": total, "score": passed / total if total else 0.0}


_table_metric_singleton = None
def _tbl_metric():
    global _table_metric_singleton
    if _table_metric_singleton is None:
        _table_metric_singleton = TableRecordMatchMetric()
    return _table_metric_singleton


def score_table_page(parser_md: str, rules: list) -> dict:
    # ParseBench table rule stores expected_markdown as the "rule" content
    if not rules:
        return {"score": 0.0, "n_rules": 0}
    # First rule carries expected_markdown
    first = rules[0]
    exp_md = first.get("expected_markdown", "")
    if not exp_md:
        # nested in rule field maybe
        return {"score": 0.0, "n_rules": len(rules)}
    try:
        values = _tbl_metric().compute(exp_md, parser_md)
        # primary metric
        if values:
            main = values[0]
            return {"score": float(main.value), "n_rules": 1}
    except Exception as e:
        return {"score": 0.0, "n_rules": len(rules), "error": f"{type(e).__name__}: {str(e)[:120]}"}
    return {"score": 0.0, "n_rules": len(rules)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parser", required=True)
    args = ap.parse_args()

    chart_rules, table_rules = load_rules()
    en_sel = [json.loads(l) for l in open(EN_SEL)]

    parser_dir = PARSER_OUT / args.parser
    out_path = OUT_DIR / f"{args.parser}.jsonl"

    n_ok = 0; n_miss = 0
    with open(out_path, "w") as out:
        for s in en_sel:
            doc_id = s["file"].replace(".pdf", "")
            md_file = parser_dir / f"{doc_id}.md"
            if not md_file.exists():
                n_miss += 1
                continue
            md = md_file.read_text(encoding="utf-8", errors="replace")
            bucket = s["bucket"]
            if bucket == "chart":
                rules = chart_rules.get(doc_id, [])
                score = score_chart_page(md, rules)
            else:
                rules = table_rules.get(doc_id, [])
                score = score_table_page(md, rules)
            rec = {
                "doc_id": doc_id,
                "parser": args.parser,
                "bucket": bucket,
                **score,
            }
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n_ok += 1
    print(f"[{args.parser}] ok={n_ok} miss={n_miss} -> {out_path}")


if __name__ == "__main__":
    main()
