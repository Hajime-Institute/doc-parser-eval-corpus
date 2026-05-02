#!/usr/bin/env python3
"""Subsample 20 QA per JP page from v2 .png.json (L1:8, L2:7, L3:5). Output unified schema."""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JP_IMG_DIR = ROOT / "data_public"
JP_SEL = ROOT / "experiments/phase0_wedge/jp_selection.jsonl"
OUT = ROOT / "experiments/phase0_wedge/jp_qa_subsample.jsonl"

random.seed(42)
TARGET = {"L1": 8, "L2": 7, "L3": 5}

sel = [json.loads(l) for l in open(JP_SEL)]
print(f"JP selected pages: {len(sel)}")

rows = 0
with open(OUT, "w") as out:
    for s in sel:
        js_path = JP_IMG_DIR / (s["file"] + ".json")  # .png.json
        data = json.loads(js_path.read_text(encoding="utf-8"))
        doc_id = s["file"].replace(".png", "")
        buckets = {"L1": [], "L2": [], "L3": []}
        for q in data.get("questions", []):
            lvl = q.get("level", "L1")
            if lvl in buckets:
                buckets[lvl].append(q)
        picked = []
        for lvl, k in TARGET.items():
            pool = buckets[lvl]
            random.shuffle(pool)
            picked.extend([{**q, "level": lvl} for q in pool[:k]])
        for i, q in enumerate(picked):
            out.write(json.dumps({
                "task_id": f"{doc_id}_q{i:02d}",
                "doc_id": doc_id,
                "lang": "jp",
                "bucket": s["bucket"],
                "category": s.get("category", ""),
                "level": q["level"],
                "question": q["question"],
                "reference_answer": q["answer"],
                "evidence_hint": q.get("evidence_hint", ""),
            }, ensure_ascii=False) + "\n")
            rows += 1

print(f"Wrote {rows} QA to {OUT}")
