#!/usr/bin/env python3
"""
Tier 2 human-IAA prep: select 25 docs × 4 parsers × 50 QA/doc = 5,000 items.

Two-stage design:
  stage=plan    : select 25 docs (12 chart + 13 table, seed=42) and build
                  an "extended QA manifest" with deterministic 50-QA indices
                  per doc (L1: 0-19, L2: 0-17, L3: 0-11 from full 100-pool).
                  Identify which (parser, doc, qa_idx) tuples already have
                  reader+judge scores vs need to be run.
  stage=extend  : run reader+judge on the MISSING (parser, doc, qa_idx) set,
                  appending to experiments/phase0_wedge/rcrr_iaa_extra/{parser}.jsonl
                  (kept separate from the main rcrr/ dir to avoid contamination).
  stage=build   : merge existing rcrr/ + rcrr_iaa_extra/ results for the 25
                  selected docs and write the 5,000-row CSV for annotation.
"""
from __future__ import annotations
import os, sys, json, argparse, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

QA_POOL = HERE / "qa"  # per-doc 100-QA JSON pool
RCRR_DIR = HERE / "rcrr"
RCRR_EXTRA_DIR = HERE / "rcrr_iaa_extra"
RCRR_EXTRA_DIR.mkdir(exist_ok=True)
PARSER_OUT = HERE / "parser_out"
SELECTION = HERE / "en_selection.jsonl"

TARGET_PARSERS = ["docling", "gemini_flash", "gpt54_mini", "llamaparse_agentic"]
# Deterministic 50-QA indices from the 100-QA pool (matching the 20-subsample
# ratio L1:8 / L2:7 / L3:5 scaled 2.5×, rounded to L1:20 / L2:18 / L3:12).
SUBSAMPLE_L1 = 20
SUBSAMPLE_L2 = 18
SUBSAMPLE_L3 = 12
N_DOCS = 25

PLAN_FILE = HERE / "iaa_tier2_plan.jsonl"
MANIFEST_FILE = HERE / "iaa_tier2_manifest.json"


def load_selection():
    return [json.loads(l) for l in open(SELECTION)]


def pick_docs(seed=42):
    import random
    random.seed(seed)
    sel = load_selection()
    charts = [d for d in sel if d["bucket"] == "chart"]
    tables = [d for d in sel if d["bucket"] == "table"]
    random.shuffle(charts); random.shuffle(tables)
    return charts[:12] + tables[:13]  # 12 + 13 = 25


def qa_indices_for_doc(doc_id: str) -> list[dict]:
    """Return 50 QA dicts with in-pool index + level, ordered L1/L2/L3."""
    pool_file = QA_POOL / f"{doc_id}.json"
    if not pool_file.exists():
        return []
    pool = json.loads(pool_file.read_text(encoding="utf-8"))
    # Walk in order and index per level
    per_level_idx = {"L1": 0, "L2": 0, "L3": 0}
    selected = []
    for i, qa in enumerate(pool):
        lv = qa.get("level", "L2")
        if lv == "L1" and per_level_idx["L1"] < SUBSAMPLE_L1:
            selected.append({"pool_idx": i, "level": "L1", "qa": qa, "per_level_idx": per_level_idx["L1"]})
            per_level_idx["L1"] += 1
        elif lv == "L2" and per_level_idx["L2"] < SUBSAMPLE_L2:
            selected.append({"pool_idx": i, "level": "L2", "qa": qa, "per_level_idx": per_level_idx["L2"]})
            per_level_idx["L2"] += 1
        elif lv == "L3" and per_level_idx["L3"] < SUBSAMPLE_L3:
            selected.append({"pool_idx": i, "level": "L3", "qa": qa, "per_level_idx": per_level_idx["L3"]})
            per_level_idx["L3"] += 1
    return selected


def load_existing_rcrr_by_taskid() -> dict[tuple, dict]:
    """Index existing rcrr/{parser}.jsonl entries by (parser, task_id)."""
    idx = {}
    for parser in TARGET_PARSERS:
        p = RCRR_DIR / f"{parser}.jsonl"
        if not p.exists():
            continue
        for line in open(p):
            r = json.loads(line)
            if r.get("lang") == "en":
                idx[(parser, r["task_id"])] = r
    return idx


def load_extra_rcrr_by_taskid() -> dict[tuple, dict]:
    idx = {}
    for parser in TARGET_PARSERS:
        p = RCRR_EXTRA_DIR / f"{parser}.jsonl"
        if not p.exists():
            continue
        for line in open(p):
            r = json.loads(line)
            idx[(parser, r["task_id"])] = r
    return idx


def task_id_for(doc_id, pool_idx):
    """Uniform task_id that does NOT collide with the main 20-subsample task_ids."""
    return f"{doc_id}_pq{pool_idx:03d}"  # "pq" = pool-QA, distinct from "q" used in main subsample


def stage_plan():
    docs = pick_docs()
    existing = load_existing_rcrr_by_taskid()

    plan_rows = []           # all 25×50×4 = 5000 target items
    missing_by_parser = defaultdict(list)  # items needing new reader+judge
    reused = 0

    for d in docs:
        doc_id = d["file"].replace(".pdf", "")
        selected_qa = qa_indices_for_doc(doc_id)
        if len(selected_qa) < SUBSAMPLE_L1 + SUBSAMPLE_L2 + SUBSAMPLE_L3:
            # Some docs may have < 50 QA in the pool; we skip them quietly and log.
            print(f"[WARN] {doc_id}: only {len(selected_qa)} QA available, skipping")
            continue
        for qsel in selected_qa:
            pool_idx = qsel["pool_idx"]
            qa = qsel["qa"]
            # Determine if this QA appears in the main 20-subsample (L1:0-7 / L2:0-6 / L3:0-4)
            in_main_sub = (
                (qsel["level"] == "L1" and qsel["per_level_idx"] < 8) or
                (qsel["level"] == "L2" and qsel["per_level_idx"] < 7) or
                (qsel["level"] == "L3" and qsel["per_level_idx"] < 5)
            )
            main_task_id = f"{doc_id}_q{qsel['per_level_idx'] + (0 if qsel['level']=='L1' else (8 if qsel['level']=='L2' else 15)):02d}"  # approx; actual subsample may differ
            # Robust: just query existing by any task_id that matches doc_id + question
            # Simpler approach: existing rcrr stores original `question` — we match by (parser, doc_id, question)

            for parser in TARGET_PARSERS:
                # Try to locate in existing data by matching (parser, doc_id, question)
                existing_match = None
                # Linear search per doc (small set) via a doc-local index
                pass  # will do below after we build a faster lookup

    # Build a doc-local index of existing rcrr keyed by (parser, doc_id, question)
    exist_by_q = defaultdict(dict)
    for (parser, tid), r in existing.items():
        exist_by_q[(parser, r["doc_id"])][r["question"]] = r

    # Re-do the plan building with the proper lookup
    plan_rows = []
    missing_by_parser = defaultdict(list)
    reused = 0

    for d in docs:
        doc_id = d["file"].replace(".pdf", "")
        selected_qa = qa_indices_for_doc(doc_id)
        if len(selected_qa) < SUBSAMPLE_L1 + SUBSAMPLE_L2 + SUBSAMPLE_L3:
            continue
        for qsel in selected_qa:
            qa = qsel["qa"]
            tid = task_id_for(doc_id, qsel["pool_idx"])
            for parser in TARGET_PARSERS:
                match = exist_by_q.get((parser, doc_id), {}).get(qa["question"])
                plan_rows.append({
                    "sample_id_placeholder": None,  # assigned later
                    "doc_id": doc_id,
                    "pool_idx": qsel["pool_idx"],
                    "level": qsel["level"],
                    "bucket": d["bucket"],
                    "question": qa["question"],
                    "reference_answer": qa.get("answer", ""),
                    "evidence_hint": qa.get("evidence_hint", ""),
                    "parser": parser,
                    "task_id": tid,
                    "has_existing": match is not None,
                })
                if match is not None:
                    reused += 1
                else:
                    missing_by_parser[parser].append({
                        "task_id": tid,
                        "doc_id": doc_id,
                        "lang": "en",
                        "bucket": d["bucket"],
                        "level": qsel["level"],
                        "question": qa["question"],
                        "reference_answer": qa.get("answer", ""),
                        "evidence_hint": qa.get("evidence_hint", ""),
                    })

    # Write plan + manifest
    with open(PLAN_FILE, "w", encoding="utf-8") as f:
        for r in plan_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    manifest = {
        "n_docs": len(set(r["doc_id"] for r in plan_rows)),
        "n_total_items": len(plan_rows),
        "n_reused_existing": reused,
        "n_missing_to_run": sum(len(v) for v in missing_by_parser.values()),
        "missing_by_parser": {k: len(v) for k, v in missing_by_parser.items()},
    }
    MANIFEST_FILE.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))

    # Write missing task lists per parser (input for `stage=extend`)
    for parser, rows in missing_by_parser.items():
        path = RCRR_EXTRA_DIR / f"{parser}_todo.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"=== Tier-2 IAA plan ===")
    print(f"Docs selected: {manifest['n_docs']}")
    print(f"Total target items: {manifest['n_total_items']}")
    print(f"Reused from existing rcrr/: {manifest['n_reused_existing']}")
    print(f"Need new reader+judge: {manifest['n_missing_to_run']}")
    print(f"  by parser: {manifest['missing_by_parser']}")


def stage_extend(concurrency=8):
    """Run reader+judge for all todo items in rcrr_iaa_extra/{parser}_todo.jsonl."""
    from run_rcrr import answer_from_full_doc
    from evaluation.run_rcrr_full import judge_answer

    for parser in TARGET_PARSERS:
        todo_path = RCRR_EXTRA_DIR / f"{parser}_todo.jsonl"
        out_path = RCRR_EXTRA_DIR / f"{parser}.jsonl"
        if not todo_path.exists():
            continue
        todo = [json.loads(l) for l in open(todo_path)]
        done_keys = set()
        if out_path.exists():
            for line in open(out_path):
                try:
                    done_keys.add(json.loads(line)["task_id"])
                except Exception:
                    pass
        pending = [q for q in todo if q["task_id"] not in done_keys]
        print(f"[{parser}] pending={len(pending)}/{len(todo)}", flush=True)

        md_cache = {}
        def get_md(doc_id):
            if doc_id in md_cache:
                return md_cache[doc_id]
            p = PARSER_OUT / parser / f"{doc_id}.md"
            md_cache[doc_id] = p.read_text(encoding="utf-8", errors="replace") if p.exists() else None
            return md_cache[doc_id]

        out_f = open(out_path, "a", encoding="utf-8")
        lock = threading.Lock()
        done = [0, 0]

        def worker(q):
            md = get_md(q["doc_id"])
            if md is None:
                return None
            ans = answer_from_full_doc(q["question"], md, q["lang"])
            j = judge_answer(q["question"], q["reference_answer"], ans, q["lang"])
            return {
                "task_id": q["task_id"], "doc_id": q["doc_id"], "parser": parser,
                "lang": q["lang"], "bucket": q["bucket"], "level": q["level"],
                "question": q["question"], "reference": q["reference_answer"],
                "answer": ans, "score": j["score"], "judge_reason": j["reason"],
            }

        with ThreadPoolExecutor(max_workers=concurrency) as ex:
            futs = [ex.submit(worker, q) for q in pending]
            for fut in as_completed(futs):
                r = fut.result()
                with lock:
                    if r is None:
                        done[1] += 1
                    else:
                        out_f.write(json.dumps(r, ensure_ascii=False) + "\n")
                        out_f.flush()
                        done[0] += 1
                        if sum(done) % 100 == 0:
                            print(f"  [{parser}] {sum(done)}/{len(pending)} ok={done[0]} skip={done[1]}", flush=True)
        out_f.close()
        print(f"[{parser}] DONE ok={done[0]} skip={done[1]}")


def stage_build():
    """Merge existing rcrr/ + rcrr_iaa_extra/ results for the 25 selected docs
    and write the 5,000-row IAA Excel-compatible CSV."""
    import csv

    existing = load_existing_rcrr_by_taskid()
    extra = load_extra_rcrr_by_taskid()
    exist_by_q = defaultdict(dict)
    for (parser, tid), r in existing.items():
        exist_by_q[(parser, r["doc_id"])][r["question"]] = r
    extra_by_q = defaultdict(dict)
    for (parser, tid), r in extra.items():
        extra_by_q[(parser, r["doc_id"])][r["question"]] = r

    docs = pick_docs()
    rows = []
    for d in docs:
        doc_id = d["file"].replace(".pdf", "")
        selected_qa = qa_indices_for_doc(doc_id)
        if len(selected_qa) < SUBSAMPLE_L1 + SUBSAMPLE_L2 + SUBSAMPLE_L3:
            continue
        for qsel in selected_qa:
            qa = qsel["qa"]
            for parser in TARGET_PARSERS:
                r = exist_by_q.get((parser, doc_id), {}).get(qa["question"]) \
                    or extra_by_q.get((parser, doc_id), {}).get(qa["question"])
                if r is None:
                    # Keep row as MISSING for visibility; human can skip
                    rows.append({
                        "doc_id": doc_id, "pool_idx": qsel["pool_idx"],
                        "level": qsel["level"], "bucket": d["bucket"],
                        "parser": parser, "question": qa["question"],
                        "reference_answer": qa.get("answer", ""),
                        "reader_answer": "(MISSING — reader output unavailable)",
                        "judge_score": "", "parser_markdown_excerpt": "",
                    })
                    continue
                pmd = PARSER_OUT / parser / f"{doc_id}.md"
                md_excerpt = ""
                if pmd.exists():
                    md_excerpt = pmd.read_text(encoding="utf-8", errors="replace")
                    if len(md_excerpt) > 1500:
                        md_excerpt = md_excerpt[:1500] + f"\n[...truncated, {len(md_excerpt)} chars]"
                rows.append({
                    "doc_id": doc_id, "pool_idx": qsel["pool_idx"],
                    "level": qsel["level"], "bucket": d["bucket"],
                    "parser": parser, "question": qa["question"],
                    "reference_answer": qa.get("answer", ""),
                    "reader_answer": r.get("answer", ""),
                    "judge_score": r.get("score", ""),
                    "parser_markdown_excerpt": md_excerpt,
                })

    # Write CSV with UTF-8 BOM for Excel compatibility
    out_csv = HERE / "human_iaa_tier2.csv"
    key_path = HERE / "human_iaa_tier2_key.jsonl"
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([
            "sample_id", "doc_id", "bucket", "level", "parser",
            "question", "reference_answer", "reader_answer",
            "parser_markdown_excerpt",
            "human_score (0/1/2)", "human_notes (optional)",
        ])
        for i, r in enumerate(rows):
            w.writerow([
                i, r["doc_id"], r["bucket"], r["level"], r["parser"],
                r["question"], r["reference_answer"], r["reader_answer"],
                r["parser_markdown_excerpt"], "", "",
            ])

    # Key file (with GPT judge score, for later IAA compute)
    with open(key_path, "w", encoding="utf-8") as f:
        for i, r in enumerate(rows):
            f.write(json.dumps({
                "sample_id": i,
                "doc_id": r["doc_id"], "parser": r["parser"],
                "bucket": r["bucket"], "level": r["level"],
                "judge_score_gpt": r["judge_score"],
            }, ensure_ascii=False) + "\n")

    # Summary
    by_parser = defaultdict(int); by_bucket = defaultdict(int); by_level = defaultdict(int)
    missing = 0
    for r in rows:
        by_parser[r["parser"]] += 1
        by_bucket[r["bucket"]] += 1
        by_level[r["level"]] += 1
        if r["judge_score"] == "":
            missing += 1
    print(f"Wrote {out_csv}")
    print(f"Wrote {key_path}")
    print(f"Total rows: {len(rows)}  (missing judge score: {missing})")
    print(f"  by parser: {dict(by_parser)}")
    print(f"  by bucket: {dict(by_bucket)}")
    print(f"  by level:  {dict(by_level)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["plan", "extend", "build"])
    ap.add_argument("--concurrency", type=int, default=8)
    args = ap.parse_args()
    if args.stage == "plan":
        stage_plan()
    elif args.stage == "extend":
        stage_extend(concurrency=args.concurrency)
    elif args.stage == "build":
        stage_build()


if __name__ == "__main__":
    main()
