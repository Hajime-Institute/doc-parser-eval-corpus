#!/usr/bin/env python3
"""
Phase 0 Wedge: ParseBench 400 pages × 100 QA (L1:20/L2:30/L3:50)
Generates QA per PDF using gemini-3.1-pro.
"""
from __future__ import annotations
import os, sys, json, argparse, threading, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
PDF_DIR = ROOT / "experiments/phase0_wedge/pdfs"
OUT_DIR = ROOT / "experiments/phase0_wedge/qa"
OUT_DIR.mkdir(parents=True, exist_ok=True)

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

MODEL = os.environ.get("QA_GEN_MODEL", "gemini-3-pro-preview")  # fallback if gemini-3.1-pro not available

PROMPT_EN = """You are a QA generator for document parsing quality evaluation.
Generate exactly 100 QA pairs from this single-page PDF.

## Difficulty distribution (strict)
- L1 (20 questions): Direct surface facts — numbers, names, labels, dates quoted verbatim from the page.
- L2 (30 questions): Cross-reference within the page — combine 2+ cells/labels/legends, multi-step lookup.
- L3 (50 questions): Reasoning — comparison, calculation, ranking, aggregation, structural relations between chart/table elements.

## Requirements
- Every QA must be answerable strictly from THIS page (no outside knowledge).
- Quote numbers, units, currency symbols, and proper nouns EXACTLY as shown.
- Answers must be concise (1-3 short sentences).
- Prioritize questions about charts, complex tables, and visually-encoded data.
- Avoid trivially identical wording across questions.

## Output format (pure JSON array, no markdown fence)
[
  {"level": "L1", "question": "...", "answer": "...", "evidence_hint": "..."},
  ...
]

Generate exactly 100 items. Output ONLY the JSON array."""


def gen_one(pdf_path: Path) -> tuple[str, list | None, str]:
    from google import genai
    from google.genai import types
    import shutil, tempfile, re
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    # Sanitize file path to avoid httpx unicode header issue on upload
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", pdf_path.name)
    with tempfile.TemporaryDirectory() as td:
        safe_path = Path(td) / safe_name
        shutil.copyfile(pdf_path, safe_path)
        uploaded = client.files.upload(file=str(safe_path))
    try:
        resp = client.models.generate_content(
            model=MODEL,
            contents=[PROMPT_EN, uploaded],
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=32000,
            ),
        )
        text = (resp.text or "").strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            if text.endswith("```"):
                text = text[:-3]
        text = text.strip()
        qa = json.loads(text)
        if not isinstance(qa, list):
            return (pdf_path.name, None, "not-a-list")
        return (pdf_path.name, qa, "")
    except Exception as e:
        return (pdf_path.name, None, f"{type(e).__name__}: {str(e)[:140]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="0 = all")
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()

    pdfs = sorted(PDF_DIR.iterdir())
    if args.limit:
        pdfs = pdfs[:args.limit]
    if args.smoke:
        pdfs = pdfs[:1]

    pending = []
    for p in pdfs:
        out = OUT_DIR / (p.stem + ".json")
        if out.exists() and out.stat().st_size > 200:
            continue
        pending.append(p)
    print(f"Pending: {len(pending)}/{len(pdfs)} (model={MODEL})", flush=True)

    lock = threading.Lock()
    done = [0, 0]  # ok, fail
    fail_log = []

    def worker(p):
        name, qa, err = gen_one(p)
        with lock:
            if qa is not None:
                out = OUT_DIR / (p.stem + ".json")
                out.write_text(json.dumps(qa, ensure_ascii=False, indent=2), encoding="utf-8")
                done[0] += 1
                n = sum(done)
                if n % 10 == 0 or args.smoke:
                    print(f"  [{n}/{len(pending)}] OK {p.name} ({len(qa)} QA)", flush=True)
            else:
                done[1] += 1
                fail_log.append((p.name, err))
                print(f"  FAIL {p.name}: {err}", flush=True)

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = [ex.submit(worker, p) for p in pending]
        for f in as_completed(futs):
            f.result()

    print(f"DONE: ok={done[0]} fail={done[1]}")
    if fail_log:
        (OUT_DIR.parent / "qa_failures.json").write_text(json.dumps(fail_log, indent=2))


if __name__ == "__main__":
    main()
