#!/usr/bin/env python3
"""Bootstrap CI for parser-level RCRR scores and pairwise rank reversals."""
import json, random, csv
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
RCRR_DIR = ROOT / "experiments/phase0_wedge/rcrr"
OUT = ROOT / "experiments/phase0_wedge/analysis/bootstrap_ci.json"

random.seed(42)

# Load per-(parser, doc_id) mean scores for EN only
docid_scores = defaultdict(list)  # (parser, bucket) -> [(doc_id, page_mean)]

for f in RCRR_DIR.glob("*.jsonl"):
    parser = f.stem
    by_doc = defaultdict(list)
    rows = [json.loads(l) for l in open(f)]
    en_rows = [r for r in rows if r.get("lang") == "en" and r.get("score") in (0, 1, 2)]
    for r in en_rows:
        by_doc[(r["bucket"], r["doc_id"])].append(r["score"] / 2.0)
    for (bucket, doc), vals in by_doc.items():
        page_mean = sum(vals) / len(vals)
        docid_scores[(parser, bucket)].append((doc, page_mean))

parsers = sorted(set(k[0] for k in docid_scores.keys()))
buckets = ["chart", "table"]

# Bootstrap
N_BOOT = 2000
results = {}
for parser in parsers:
    results[parser] = {}
    for bucket in buckets:
        pool = docid_scores.get((parser, bucket), [])
        if len(pool) < 5:
            continue
        means = []
        vals = [v for _, v in pool]
        n = len(vals)
        for _ in range(N_BOOT):
            sample = [vals[random.randrange(n)] for _ in range(n)]
            means.append(sum(sample) / n)
        means.sort()
        lo = means[int(0.025 * N_BOOT)]
        hi = means[int(0.975 * N_BOOT)]
        results[parser][bucket] = {
            "n": n,
            "mean": sum(vals) / n,
            "ci95": [lo, hi],
        }

print("=== Per-parser bootstrap CI (N=2000) ===")
for parser in parsers:
    for bucket in buckets:
        if bucket not in results.get(parser, {}):
            continue
        r = results[parser][bucket]
        print(f"  {parser:22s} {bucket:6s} n={r['n']:3d} mean={r['mean']:.3f} 95% CI=[{r['ci95'][0]:.3f}, {r['ci95'][1]:.3f}]")

# Pairwise differences: is the rank reversal significant?
# For each (parser_a, parser_b, bucket), compute paired difference where both parse the same page
print("\n=== Pairwise rank reversal significance (parser_a minus parser_b on shared pages) ===")
pairs = {}
for i, pa in enumerate(parsers):
    for pb in parsers[i+1:]:
        for bucket in buckets:
            pa_dict = dict(docid_scores.get((pa, bucket), []))
            pb_dict = dict(docid_scores.get((pb, bucket), []))
            shared = sorted(set(pa_dict.keys()) & set(pb_dict.keys()))
            if len(shared) < 10:
                continue
            diffs = [pa_dict[d] - pb_dict[d] for d in shared]
            n = len(diffs)
            boot = []
            for _ in range(N_BOOT):
                sample = [diffs[random.randrange(n)] for _ in range(n)]
                boot.append(sum(sample) / n)
            boot.sort()
            lo = boot[int(0.025 * N_BOOT)]
            hi = boot[int(0.975 * N_BOOT)]
            mean = sum(diffs) / n
            sig = "*" if lo * hi > 0 else " "
            pairs[f"{pa}_vs_{pb}_{bucket}"] = {
                "n": n,
                "mean_diff": mean,
                "ci95": [lo, hi],
                "significant": sig == "*",
            }
            print(f"  {sig} {pa[:22]:22s} - {pb[:22]:22s} {bucket:6s} n={n:3d} diff={mean:+.3f} CI=[{lo:+.3f}, {hi:+.3f}]")

with open(OUT, "w") as f:
    json.dump({"per_parser": results, "pairs": pairs}, f, indent=2)
print(f"\nSaved: {OUT}")
