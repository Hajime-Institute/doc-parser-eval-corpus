#!/usr/bin/env python3
"""Exp Z: run olmOCR-2-7B-1025 via DeepInfra on EN ParseBench chart pages,
then PB strict eval and RCRR_full."""
from __future__ import annotations
import os, sys, json, base64, threading, argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

PDF_DIR = ROOT / "experiments/phase0_wedge/pdfs"
EN_SEL = ROOT / "experiments/phase0_wedge/en_selection.jsonl"
OUT_DIR = ROOT / "experiments/phase0_wedge/parser_out/olmocr2"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PROMPT = ("Convert this PDF page to clean Markdown. Preserve all text, tables, "
          "headings, and numbers exactly. Use Markdown table syntax for tables. "
          "Represent figures and charts as [Figure: description].")


def pdf_to_png_base64(pdf_path: Path) -> str:
    from pdf2image import convert_from_path
    images = convert_from_path(str(pdf_path), dpi=150, first_page=1, last_page=1)
    if not images:
        raise RuntimeError("pdf2image returned no images")
    from io import BytesIO
    buf = BytesIO()
    images[0].save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def parse_olmocr2(pdf_path: Path) -> str | None:
    from openai import OpenAI
    client = OpenAI(
        api_key=os.environ["DEEPINFRA_API_KEY"],
        base_url="https://api.deepinfra.com/v1/openai",
        timeout=180,
    )
    try:
        b64 = pdf_to_png_base64(pdf_path)
        resp = client.chat.completions.create(
            model="allenai/olmOCR-2-7B-1025",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                    {"type": "text", "text": PROMPT},
                ],
            }],
            max_tokens=6000,
        )
        return resp.choices[0].message.content
    except Exception as e:
        print(f"  [ERROR] {pdf_path.name}: {type(e).__name__}: {str(e)[:120]}", flush=True)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--concurrency", type=int, default=4)
    args = ap.parse_args()

    # EN chart pages only
    chart_pages = [json.loads(l)["file"] for l in open(EN_SEL) if json.loads(l)["bucket"] == "chart"]
    print(f"Chart pages: {len(chart_pages)}", flush=True)

    pending = [p for p in chart_pages if not (OUT_DIR / p.replace(".pdf", ".md")).exists()]
    print(f"Pending: {len(pending)}", flush=True)

    lock = threading.Lock()
    done = [0, 0]

    def worker(fname):
        pdf_path = PDF_DIR / fname
        if not pdf_path.exists():
            return
        md = parse_olmocr2(pdf_path)
        with lock:
            if md:
                (OUT_DIR / fname.replace(".pdf", ".md")).write_text(md, encoding="utf-8")
                done[0] += 1
                n = sum(done)
                if n % 10 == 0:
                    print(f"  {n}/{len(pending)} ok={done[0]} fail={done[1]}", flush=True)
            else:
                done[1] += 1

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = [ex.submit(worker, p) for p in pending]
        for f in as_completed(futs):
            f.result()

    print(f"DONE parse: ok={done[0]} fail={done[1]}")


if __name__ == "__main__":
    main()
