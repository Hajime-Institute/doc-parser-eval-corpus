#!/usr/bin/env python3
"""
Phase 0 Wedge analysis: correlate ParseBench intrinsic per-page score with
RCRR extrinsic (per-page mean QA score) across parsers.

Outputs:
- wedge_summary.csv: per-parser aggregated intrinsic/extrinsic
- wedge_pairs.csv: per-page-per-parser paired data
- wedge_scatter.png: 2x2 scatter (chart/table x scale)
- wedge_stats.json: correlations per parser
"""
from __future__ import annotations
import json, argparse
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
PB_DIR = ROOT / "experiments/phase0_wedge/parsebench_scores"
RCRR_DIR = ROOT / "experiments/phase0_wedge/rcrr"
OUT_DIR = ROOT / "experiments/phase0_wedge/analysis"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_intrinsic():
    per_page = {}  # (parser, doc_id) -> {bucket, score}
    for f in PB_DIR.glob("*.jsonl"):
        parser = f.stem
        for line in open(f):
            r = json.loads(line)
            per_page[(parser, r["doc_id"])] = {"bucket": r["bucket"], "score": r["score"]}
    return per_page


def load_extrinsic_en():
    """Aggregate RCRR scores per (parser, doc_id) for EN only (normalized to [0,1])."""
    per_page = defaultdict(list)
    for f in RCRR_DIR.glob("*.jsonl"):
        parser = f.stem
        for line in open(f):
            r = json.loads(line)
            if r["lang"] != "en":
                continue
            score = r.get("score", -1)
            if score in (0, 1, 2):
                per_page[(parser, r["doc_id"])].append(score / 2.0)
    return {k: sum(v) / len(v) for k, v in per_page.items() if v}


def pearson(xs, ys):
    n = len(xs)
    if n < 2: return 0.0
    mx = sum(xs) / n; my = sum(ys) / n
    num = sum((x-mx)*(y-my) for x,y in zip(xs,ys))
    dx = sum((x-mx)**2 for x in xs) ** 0.5
    dy = sum((y-my)**2 for y in ys) ** 0.5
    if dx == 0 or dy == 0: return 0.0
    return num / (dx * dy)


def spearman(xs, ys):
    def ranks(vs):
        paired = sorted(range(len(vs)), key=lambda i: vs[i])
        r = [0]*len(vs)
        for rank, i in enumerate(paired):
            r[i] = rank
        return r
    return pearson(ranks(xs), ranks(ys))


def main():
    intr = load_intrinsic()
    extr = load_extrinsic_en()
    print(f"Intrinsic pairs: {len(intr)}")
    print(f"Extrinsic pairs: {len(extr)}")

    parsers = sorted(set(k[0] for k in intr.keys()) | set(k[0] for k in extr.keys()))
    print(f"Parsers: {parsers}")

    # Build joined rows
    rows = []
    for (parser, doc), i_rec in intr.items():
        e_score = extr.get((parser, doc))
        if e_score is None:
            continue
        rows.append({
            "parser": parser,
            "doc_id": doc,
            "bucket": i_rec["bucket"],
            "intrinsic": i_rec["score"],
            "extrinsic": e_score,
        })
    print(f"Joined pairs: {len(rows)}")

    # Per-parser stats + bucket split
    stats = {}
    for parser in parsers:
        prows = [r for r in rows if r["parser"] == parser]
        if not prows: continue
        xs = [r["intrinsic"] for r in prows]
        ys = [r["extrinsic"] for r in prows]
        stats[parser] = {
            "n": len(prows),
            "intrinsic_mean": sum(xs)/len(xs),
            "extrinsic_mean": sum(ys)/len(ys),
            "pearson_r": pearson(xs, ys),
            "spearman_rho": spearman(xs, ys),
        }
        for b in ("chart","table"):
            br = [r for r in prows if r["bucket"] == b]
            if len(br) >= 2:
                bx = [r["intrinsic"] for r in br]
                by = [r["extrinsic"] for r in br]
                stats[parser][f"{b}_pearson_r"] = pearson(bx, by)
                stats[parser][f"{b}_n"] = len(br)

    # Write outputs
    import csv
    with open(OUT_DIR / "wedge_pairs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["parser","doc_id","bucket","intrinsic","extrinsic"])
        w.writeheader()
        w.writerows(rows)

    with open(OUT_DIR / "wedge_stats.json", "w") as f:
        json.dump(stats, f, indent=2)

    # Console summary
    print("\n=== Wedge summary ===")
    for p, s in stats.items():
        print(f"  {p:22s} n={s['n']:3d} intr={s['intrinsic_mean']:.3f} extr={s['extrinsic_mean']:.3f} r={s['pearson_r']:+.3f} rho={s['spearman_rho']:+.3f}")

    # Scissor plot: parser-aggregate intrinsic vs extrinsic with published PB as third axis
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        # Published PB aggregate (Table 5) for the 4 parsers we evaluated; fallback strict if missing
        pb_published = {
            "docling": {"chart": 52.8, "table": 66.4},
            "gemini_flash": {"chart": 64.8, "table": 89.9},  # Gemini 3 Flash as proxy
            "gpt54_mini": {"chart": 30.1, "table": 69.8},    # GPT-5 Mini as proxy
            "llamaparse_agentic": {"chart": 78.1, "table": 90.7},
            "llamaparse_ce": {"chart": 66.7, "table": 73.2},
            "marker": {"chart": 0.0, "table": 0.0},  # not in PB leaderboard
            "azure_di": {"chart": 1.6, "table": 86.0},  # ParseBench Table 5
            "textract": {"chart": 6.0, "table": 84.6},  # ParseBench Table 5
            "reducto":  {"chart": 57.0, "table": 70.3}, # ParseBench Table 5
            "qwen3vl": {"chart": 28.2, "table": 74.7},   # ParseBench Table 5 (Qwen3-VL)
            # mineru: not in PB Table 5; we use our strict re-run instead
        }
        # RCRR aggregate per parser per bucket.  For parsers without a local
        # intrinsic run (e.g. Azure DI), we still want them in the scatter
        # using their published PB value; rebuild agg from RCRR jsonl directly
        # so the scatter is not gated on intrinsic availability.
        agg = defaultdict(lambda: defaultdict(list))
        for f in RCRR_DIR.glob("*.jsonl"):
            parser_name = f.stem
            page_scores = defaultdict(list)
            for line in open(f):
                r = json.loads(line)
                if r.get("lang") != "en":
                    continue
                s = r.get("score")
                if s in (0, 1, 2):
                    page_scores[(r["doc_id"], r["bucket"])].append(s / 2.0)
            for (doc, bucket), vals in page_scores.items():
                agg[parser_name][bucket].append(sum(vals) / len(vals))

        fig, ax = plt.subplots(1, 1, figsize=(10, 6))
        markers = {"chart":"o","table":"s"}
        colors = {"docling":"#1f77b4","gemini_flash":"#d62728","gpt54_mini":"#2ca02c","llamaparse_agentic":"#9467bd","llamaparse_ce":"#ff7f0e","marker":"#8c564b","azure_di":"#17becf","textract":"#e377c2","reducto":"#bcbd22","qwen3vl":"#7f7f7f","mineru":"#aec7e8"}
        plot_parsers = sorted(set(parsers) | set(agg.keys()))
        # short labels for plot markers (kept brief to limit overlap)
        parser_pretty = {"docling":"Docling","gemini_flash":"Gemini","gpt54_mini":"GPT",
                         "llamaparse_agentic":"LP Ag.","llamaparse_ce":"LP CE","marker":"Marker",
                         "azure_di":"Azure","textract":"Textract","reducto":"Reducto",
                         "qwen3vl":"Qwen3","mineru":"MinerU"}
        # full names for the legend on the right
        parser_full = {"docling":"Docling","gemini_flash":"Gemini 2.5 Flash","gpt54_mini":"GPT-5.4-mini",
                       "llamaparse_agentic":"LlamaParse Agentic","llamaparse_ce":"LlamaParse CE",
                       "marker":"Marker","azure_di":"Azure DI","textract":"Amazon Textract",
                       "reducto":"Reducto","qwen3vl":"Qwen3-VL","mineru":"MinerU"}
        texts = []
        scatter_xs = []  # for adjustText avoidance
        scatter_ys = []
        for p in plot_parsers:
            if p not in pb_published: continue
            for bucket in ("chart","table"):
                if bucket not in agg[p]: continue
                x = pb_published[p][bucket]
                y = sum(agg[p][bucket])/len(agg[p][bucket]) * 100
                ax.scatter(x, y, s=140, marker=markers[bucket], color=colors.get(p,"gray"),
                           edgecolor='black', linewidth=1.0, zorder=5)
                label = f"{parser_pretty.get(p, p[:6])} ({bucket[0]})"
                texts.append(ax.text(x, y, label, fontsize=8, zorder=6))
                scatter_xs.append(x); scatter_ys.append(y)
        ax.plot([0,100],[0,100], color='gray', linestyle='--', alpha=0.5,
                label='y = x  (intrinsic predicts downstream)')
        ax.set_xlim(0, 100); ax.set_ylim(0, 100)
        ax.set_xlabel("ParseBench published score (%)", fontsize=11)
        ax.set_ylabel("Downstream RCRR (%)", fontsize=11)
        ax.grid(alpha=0.3)
        # legends outside plot to the right: shape/dashed + parser-color (full names)
        from matplotlib.lines import Line2D
        shape_handles = [
            Line2D([0],[0], marker='o', color='w', markerfacecolor='gray', markeredgecolor='black',
                   markersize=10, label='chart (c)'),
            Line2D([0],[0], marker='s', color='w', markerfacecolor='gray', markeredgecolor='black',
                   markersize=10, label='table (t)'),
            Line2D([0],[0], color='gray', linestyle='--', alpha=0.5,
                   label='y = x  (intrinsic = downstream)'),
        ]
        leg1 = ax.legend(handles=shape_handles, loc='upper left', bbox_to_anchor=(1.02, 1.0),
                         fontsize=9, frameon=False)
        ax.add_artist(leg1)
        # parser color legend with full names, ordered to match table 1
        legend_order = ["docling","marker","azure_di","textract","reducto","gemini_flash",
                        "gpt54_mini","mineru","qwen3vl","llamaparse_ce","llamaparse_agentic"]
        parser_handles = []
        for p in legend_order:
            if p not in colors: continue
            parser_handles.append(
                Line2D([0],[0], marker='o', color='w', markerfacecolor=colors[p],
                       markeredgecolor='black', markersize=8, label=parser_full.get(p, p))
            )
        ax.legend(handles=parser_handles, loc='upper left', bbox_to_anchor=(1.02, 0.78),
                  fontsize=8, title='parser', frameon=False)
        # auto-arrange labels to avoid overlap; aggressive force values
        try:
            from adjustText import adjust_text
            adjust_text(texts, x=scatter_xs, y=scatter_ys, ax=ax,
                        expand=(2.0, 2.0),
                        force_text=(1.0, 1.4), force_points=(0.8, 1.0),
                        max_move=80,
                        arrowprops=dict(arrowstyle='-', color='gray', alpha=0.5, lw=0.5))
        except Exception as _e:
            print(f"adjustText failed: {_e}")
        fig.tight_layout()
        out_png = OUT_DIR / "wedge_scatter.png"
        fig.savefig(out_png, dpi=150)
        fig.savefig(OUT_DIR / "wedge_scatter.pdf")
        print(f"\nScissor plot saved: {out_png}")
    except Exception as e:
        import traceback; traceback.print_exc()
        print(f"plot error: {e}")


if __name__ == "__main__":
    main()
