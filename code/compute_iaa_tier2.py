#!/usr/bin/env python3
"""
Tier-2 IAA analysis: human vs GPT-5.4-mini judge.

Reads:
  human_iaa_tier2_scored.csv  — user-annotated (column `human_score (0/1/2)` filled)
  human_iaa_tier2_key.jsonl   — GPT judge scores keyed by sample_id

Computes:
  - Overall: N, agreement, Cohen's kappa, false-judge-rate with 95% CI (binomial)
  - Per-parser, per-bucket, per-level breakdowns
  - Confusion matrix

Writes: human_iaa_tier2_results.json
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent
CSV_PATH = HERE / "human_iaa_tier2_scored.csv"
KEY_PATH = HERE / "human_iaa_tier2_key.jsonl"
OUT = HERE / "human_iaa_tier2_results.json"


def cohen_kappa(a: list[int], b: list[int], categories: list[int]) -> float:
    n = len(a)
    if n == 0:
        return 0.0
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa = Counter(a); pb = Counter(b)
    pe = sum((pa[c] / n) * (pb[c] / n) for c in categories)
    if pe == 1.0:
        return 1.0
    return (po - pe) / (1 - pe)


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score CI for a binomial proportion (more accurate than normal approx at small counts)."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    halfw = (z / denom) * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return (max(0.0, centre - halfw), min(1.0, centre + halfw))


def main():
    if not CSV_PATH.exists():
        print(f"[ERR] {CSV_PATH} not found")
        return
    if not KEY_PATH.exists():
        print(f"[ERR] {KEY_PATH} not found")
        return

    # Load key
    key = {}
    for line in open(KEY_PATH):
        d = json.loads(line)
        key[d["sample_id"]] = d

    # Load human scores
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8-sig")))
    paired = []
    missing_judge = 0
    unannotated = 0
    malformed = 0
    for r in rows:
        try:
            sid = int(r["sample_id"])
        except (ValueError, KeyError):
            malformed += 1
            continue
        h = (r.get("human_score (0/1/2)") or "").strip()
        if h not in ("0", "1", "2"):
            unannotated += 1
            continue
        k = key.get(sid)
        if k is None or k["judge_score_gpt"] == "":
            missing_judge += 1
            continue
        paired.append({
            "sample_id": sid,
            "human": int(h),
            "judge": int(k["judge_score_gpt"]),
            "parser": r["parser"],
            "bucket": r["bucket"],
            "level": r["level"],
            "doc_id": r["doc_id"],
        })

    n = len(paired)
    if n == 0:
        print("No paired rows — fill in human_score column first.")
        return
    if unannotated:
        print(f"(skipped {unannotated} un-annotated rows)")
    if missing_judge:
        print(f"(skipped {missing_judge} rows with missing judge score)")

    human = [p["human"] for p in paired]
    judge = [p["judge"] for p in paired]
    cats = [0, 1, 2]

    kappa = cohen_kappa(human, judge, cats)
    agree = sum(1 for h, j in zip(human, judge) if h == j) / n
    false_k = n - sum(1 for h, j in zip(human, judge) if h == j)
    false_rate = false_k / n
    fr_lo, fr_hi = wilson_ci(false_k, n)

    # Confusion matrix
    cm = [[0]*3 for _ in range(3)]
    for h, j in zip(human, judge):
        cm[h][j] += 1

    # Per-parser
    per_parser = {}
    for p_name in sorted(set(p["parser"] for p in paired)):
        ps = [x for x in paired if x["parser"] == p_name]
        if not ps: continue
        h_ = [x["human"] for x in ps]; j_ = [x["judge"] for x in ps]
        agr = sum(1 for a,b in zip(h_,j_) if a==b) / len(ps)
        per_parser[p_name] = {
            "n": len(ps),
            "agreement": round(agr, 4),
            "kappa": round(cohen_kappa(h_, j_, cats), 4),
            "false_rate": round(1 - agr, 4),
        }

    # Per-bucket
    per_bucket = {}
    for b_name in sorted(set(p["bucket"] for p in paired)):
        ps = [x for x in paired if x["bucket"] == b_name]
        if not ps: continue
        h_ = [x["human"] for x in ps]; j_ = [x["judge"] for x in ps]
        agr = sum(1 for a,b in zip(h_,j_) if a==b) / len(ps)
        per_bucket[b_name] = {
            "n": len(ps),
            "agreement": round(agr, 4),
            "kappa": round(cohen_kappa(h_, j_, cats), 4),
        }

    # Per-level
    per_level = {}
    for lv in sorted(set(p["level"] for p in paired)):
        ps = [x for x in paired if x["level"] == lv]
        if not ps: continue
        h_ = [x["human"] for x in ps]; j_ = [x["judge"] for x in ps]
        agr = sum(1 for a,b in zip(h_,j_) if a==b) / len(ps)
        per_level[lv] = {
            "n": len(ps),
            "agreement": round(agr, 4),
            "kappa": round(cohen_kappa(h_, j_, cats), 4),
        }

    results = {
        "n": n,
        "overall": {
            "agreement": round(agree, 4),
            "kappa": round(kappa, 4),
            "false_judge_rate": round(false_rate, 4),
            "false_judge_95CI": [round(fr_lo, 4), round(fr_hi, 4)],
        },
        "confusion_matrix_human_by_judge": {
            "row_human_col_judge_0_1_2": cm,
        },
        "per_parser": per_parser,
        "per_bucket": per_bucket,
        "per_level": per_level,
        "unannotated_rows": unannotated,
    }

    OUT.write_text(json.dumps(results, indent=2, ensure_ascii=False))

    print(f"\n=== Human vs GPT-5.4-mini judge — Tier-2 IAA ===")
    print(f"N paired            : {n}")
    print(f"Agreement           : {agree:.4f}")
    print(f"Cohen's kappa       : {kappa:.4f}")
    print(f"False judge rate    : {false_rate:.4f}  (95% Wilson CI: [{fr_lo:.4f}, {fr_hi:.4f}])")
    print(f"\nConfusion matrix (rows=human, cols=judge, indices 0/1/2):")
    for i, row in enumerate(cm):
        print(f"  human={i}: {row}")
    print(f"\nPer-parser:")
    for p, v in per_parser.items():
        print(f"  {p:22s} n={v['n']:4d}  agree={v['agreement']:.4f}  kappa={v['kappa']:.4f}  false={v['false_rate']:.4f}")
    print(f"\nPer-bucket:")
    for b, v in per_bucket.items():
        print(f"  {b:6s} n={v['n']:4d}  agree={v['agreement']:.4f}  kappa={v['kappa']:.4f}")
    print(f"\nPer-level:")
    for lv, v in per_level.items():
        print(f"  {lv} n={v['n']:4d}  agree={v['agreement']:.4f}  kappa={v['kappa']:.4f}")
    print(f"\nSaved: {OUT}")


if __name__ == "__main__":
    main()
