#!/usr/bin/env python3
"""Classify each v2 JP page image into 4 layout categories using Gemini."""
from __future__ import annotations
import os, json, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
IMG_DIR = ROOT / "data_public"
OUT = ROOT / "experiments/phase0_wedge/jp_layout_classification.jsonl"

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

PROMPT = """You are a document layout classifier. Analyze the page image and classify it.

Category definitions:
- "chart_only" = chart present (bar/line/pie/scatter/data-vis), no meaningful table
- "table_only" = table present (structured rows x columns grid), no chart
- "slides_mixed" = BOTH chart AND table visible, OR chart+infographic combined with narrative text (typical IR deck / earnings presentation slide)
- "text_only" = primarily narrative body or bullet list, no chart and no grid table

Return a JSON object with fields: category, has_chart (bool), has_table (bool), has_text_paragraph (bool)."""


def classify(img_path: Path):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    with open(img_path, "rb") as f:
        data = f.read()
    try:
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                PROMPT,
                types.Part.from_bytes(data=data, mime_type="image/png"),
            ],
            config=types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=1024,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
                response_mime_type="application/json",
                response_schema={
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "enum": ["chart_only","table_only","slides_mixed","text_only"]},
                        "has_chart": {"type": "boolean"},
                        "has_table": {"type": "boolean"},
                        "has_text_paragraph": {"type": "boolean"},
                    },
                    "required": ["category","has_chart","has_table"],
                },
            ),
        )
        text = (resp.text or "").strip()
        obj = json.loads(text)
        obj["file"] = img_path.name
        return obj
    except Exception as e:
        return {"file": img_path.name, "error": f"{type(e).__name__}: {str(e)[:120]}"}


def main():
    pngs = sorted([p for p in IMG_DIR.iterdir() if p.suffix == ".png"])
    done_files = set()
    if OUT.exists():
        with open(OUT) as f:
            for ln in f:
                try: done_files.add(json.loads(ln)["file"])
                except: pass
    pending = [p for p in pngs if p.name not in done_files]
    print(f"Pending: {len(pending)}/{len(pngs)}", flush=True)

    lock = threading.Lock()
    cnt = [0, 0]
    with open(OUT, "a") as out_f:
        with ThreadPoolExecutor(max_workers=10) as ex:
            futs = {ex.submit(classify, p): p for p in pending}
            for fut in as_completed(futs):
                r = fut.result()
                with lock:
                    out_f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    out_f.flush()
                    if "error" in r: cnt[1] += 1
                    else: cnt[0] += 1
                    n = sum(cnt)
                    if n % 20 == 0:
                        print(f"  {n}/{len(pending)} ok={cnt[0]} fail={cnt[1]}", flush=True)
    print(f"DONE: ok={cnt[0]} fail={cnt[1]}")


if __name__ == "__main__":
    main()
