#!/usr/bin/env python3
"""
Phase 0 Wedge: Run parsers on 600 selected pages (JP 300 + EN 300).
Reuses parse_with_* from src/parsers/run_all_parsers.py where possible.
"""
from __future__ import annotations
import os, sys, json, argparse, threading, io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

OUT_ROOT = ROOT / "experiments/phase0_wedge/parser_out"
OUT_ROOT.mkdir(parents=True, exist_ok=True)

# JP: v2 png files live under data_public/; need to build single-page PDF from png for parsers that want PDF
# EN: ParseBench PDFs already in experiments/phase0_wedge/pdfs/
JP_IMG_DIR = ROOT / "data_public"
EN_PDF_DIR = ROOT / "experiments/phase0_wedge/pdfs"
JP_PDF_DIR = ROOT / "experiments/phase0_wedge/jp_pdfs"
JP_PDF_DIR.mkdir(parents=True, exist_ok=True)


def png_to_pdf(png_path: Path, pdf_path: Path):
    """Convert a png to a single-page PDF (for parsers expecting PDF input)."""
    if pdf_path.exists() and pdf_path.stat().st_size > 0:
        return
    from PIL import Image
    img = Image.open(png_path).convert("RGB")
    img.save(str(pdf_path), "PDF", resolution=150.0)


def load_selections():
    pages = []
    for line in open(ROOT / "experiments/phase0_wedge/jp_selection.jsonl"):
        d = json.loads(line)
        png = JP_IMG_DIR / d["file"]  # .png
        doc_id = d["file"].replace(".png","")
        pdf = JP_PDF_DIR / (doc_id + ".pdf")
        png_to_pdf(png, pdf)
        pages.append({"doc_id": doc_id, "pdf_path": pdf, "lang":"jp", "bucket": d["bucket"], "category": d.get("category","")})
    for line in open(ROOT / "experiments/phase0_wedge/en_selection.jsonl"):
        d = json.loads(line)
        pdf = EN_PDF_DIR / d["file"]
        doc_id = d["file"].replace(".pdf","")
        pages.append({"doc_id": doc_id, "pdf_path": pdf, "lang":"en", "bucket": d["bucket"], "category": "parsebench"})
    return pages


# Import parser functions
import torch
torch.set_default_device("cpu")  # fix Marker MPS meta tensor issue
os.environ["TORCH_DEVICE"] = "cpu"

from parsers.run_all_parsers import (
    parse_with_gpt54_mini,
    parse_with_marker,
    parse_with_docling,
)

PARSE_PROMPT = "Convert this PDF to Markdown. Preserve all text, tables, headings, and numbers exactly. Use Markdown table syntax for tables. Represent figures as [Figure: description]."


def parse_with_gemini_flash(pdf_path: Path, doc_id: str):
    from google import genai
    from google.genai import types
    import httpx, shutil, tempfile, re
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"client_args": {"timeout": httpx.Timeout(180.0)}},
    )
    try:
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", pdf_path.name)
        with tempfile.TemporaryDirectory() as td:
            safe_path = Path(td) / safe_name
            shutil.copyfile(pdf_path, safe_path)
            uploaded = client.files.upload(file=str(safe_path))
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[PARSE_PROMPT, uploaded],
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    max_output_tokens=16000,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                ),
            )
            return response.text
    except Exception as e:
        print(f"  [ERROR] gemini_flash: {doc_id}: {type(e).__name__}: {str(e)[:120]}", flush=True)
        return None


def parse_with_llamaparse_agentic(pdf_path: Path, doc_id: str):
    try:
        from llama_cloud_services import LlamaParse
        parser = LlamaParse(
            api_key=os.environ["LLAMA_CLOUD_API_KEY"],
            preset="agentic",
            result_type="markdown",
        )
        result = parser.parse(str(pdf_path))
        docs = result.get_markdown_documents(split_by_page=False)
        return "\n\n".join(d.text for d in docs)
    except Exception as e:
        print(f"  [ERROR] llamaparse_agentic: {doc_id}: {type(e).__name__}: {str(e)[:160]}", flush=True)
        return None


def parse_with_llamaparse_ce(pdf_path: Path, doc_id: str):
    try:
        from llama_cloud_services import LlamaParse
        parser = LlamaParse(
            api_key=os.environ["LLAMA_CLOUD_API_KEY"],
            preset="cost_effective",
            result_type="markdown",
        )
        result = parser.parse(str(pdf_path))
        docs = result.get_markdown_documents(split_by_page=False)
        return "\n\n".join(d.text for d in docs)
    except Exception as e:
        print(f"  [ERROR] llamaparse_ce: {doc_id}: {type(e).__name__}: {str(e)[:160]}", flush=True)
        return None


def parse_with_olmocr(pdf_path: Path, doc_id: str):
    try:
        import base64, requests
        pdf_b64 = base64.b64encode(pdf_path.read_bytes()).decode()
        response = requests.post(
            "https://api.deepinfra.com/v1/inference/allenai/olmOCR-7B-0725",
            headers={"Authorization": f"Bearer {os.environ['DEEPINFRA_API_KEY']}"},
            json={"pdf": pdf_b64, "max_tokens": 8000},
            timeout=180,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("text") or data.get("output") or data.get("result") or json.dumps(data)[:4000]
    except Exception as e:
        print(f"  [ERROR] olmocr: {doc_id}: {type(e).__name__}: {str(e)[:160]}", flush=True)
        return None


def parse_with_azure_di(pdf_path: Path, doc_id: str):
    """Azure Document Intelligence prebuilt-layout → markdown 出力"""
    try:
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        from azure.ai.documentintelligence.models import AnalyzeDocumentRequest, DocumentContentFormat
        from azure.core.credentials import AzureKeyCredential

        endpoint = os.environ["AZURE_DI_ENDPOINT"]
        key = os.environ["AZURE_DI_KEY"]
        client = DocumentIntelligenceClient(endpoint=endpoint, credential=AzureKeyCredential(key))

        pdf_bytes = pdf_path.read_bytes()
        poller = client.begin_analyze_document(
            "prebuilt-layout",
            AnalyzeDocumentRequest(bytes_source=pdf_bytes),
            output_content_format=DocumentContentFormat.MARKDOWN,
        )
        result = poller.result()
        return result.content or ""
    except Exception as e:
        print(f"  [ERROR] azure_di: {doc_id}: {type(e).__name__}: {str(e)[:160]}", flush=True)
        return None


def parse_with_reducto(pdf_path: Path, doc_id: str):
    """Reducto parse API → markdown via chunk.embed join (3-min per-call timeout)"""
    try:
        import reducto, httpx
        client = reducto.Reducto(
            api_key=os.environ["REDUCTO_API_KEY"],
            timeout=httpx.Timeout(180.0, connect=30.0),
            max_retries=1,
        )
        upload = client.upload(
            file=reducto.file_from_path(str(pdf_path)),
            extension="pdf",
        )
        result = client.parse.run(input=upload.file_id)
        chunks = result.result.chunks
        md = "\n\n".join(c.embed for c in chunks)
        return md or ""
    except Exception as e:
        print(f"  [ERROR] reducto: {doc_id}: {type(e).__name__}: {str(e)[:200]}", flush=True)
        return None


_MINERU_LOCK = threading.Lock()  # MinerU not safe for concurrent calls (global model state)


def parse_with_mineru(pdf_path: Path, doc_id: str):
    """MinerU 2.x pipeline backend, local CPU. Caller should use concurrency=1."""
    import tempfile, shutil
    try:
        from mineru.cli.common import do_parse
    except Exception as e:
        print(f"  [ERROR] mineru import: {type(e).__name__}: {e}", flush=True)
        return None
    try:
        with _MINERU_LOCK:
            with tempfile.TemporaryDirectory() as td:
                pdf_bytes = pdf_path.read_bytes()
                name = pdf_path.stem
                lang = "ja" if "/jp_pdfs/" in str(pdf_path) else "en"
                do_parse(
                    output_dir=td,
                    pdf_file_names=[name],
                    pdf_bytes_list=[pdf_bytes],
                    p_lang_list=[lang],
                    backend="pipeline",
                    f_draw_layout_bbox=False,
                    f_draw_span_bbox=False,
                    f_dump_middle_json=False,
                    f_dump_model_output=False,
                    f_dump_orig_pdf=False,
                    f_dump_content_list=False,
                )
                md_path = Path(td) / name / "auto" / f"{name}.md"
                if md_path.exists():
                    return md_path.read_text(encoding="utf-8")
                # fallback: any .md under td
                for p in Path(td).rglob("*.md"):
                    return p.read_text(encoding="utf-8")
                return None
    except Exception as e:
        print(f"  [ERROR] mineru: {doc_id}: {type(e).__name__}: {str(e)[:200]}", flush=True)
        return None


_QWEN_PARSE_PROMPT = (
    "Convert this page to Markdown. Preserve all text, tables, headings, "
    "and numbers exactly. Use Markdown table syntax for tables. "
    "Represent figures as [Figure: description]."
)


def parse_with_qwen3vl(pdf_path: Path, doc_id: str):
    """Qwen3-VL-30B-A3B-Instruct via DeepInfra OpenAI-compatible chat API.
    Renders the (single) PDF page to PNG at 150 DPI, base64-encodes, and asks
    for Markdown. Returns None on any failure."""
    import base64, requests
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(pdf_path)
        pix = doc[0].get_pixmap(dpi=150)
        png_bytes = pix.tobytes("png")
        doc.close()
        b64 = base64.b64encode(png_bytes).decode()
        for attempt in range(3):
            try:
                r = requests.post(
                    "https://api.deepinfra.com/v1/openai/chat/completions",
                    headers={
                        "Authorization": f"Bearer {os.environ['DEEPINFRA_API_KEY']}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "Qwen/Qwen3-VL-30B-A3B-Instruct",
                        "messages": [{
                            "role": "user",
                            "content": [
                                {"type": "text", "text": _QWEN_PARSE_PROMPT},
                                {"type": "image_url",
                                 "image_url": {"url": f"data:image/png;base64,{b64}"}},
                            ],
                        }],
                        "max_tokens": 8000,
                        "temperature": 0.1,
                    },
                    timeout=180,
                )
                if r.status_code == 200:
                    return r.json()["choices"][0]["message"]["content"]
                if r.status_code in (429, 502, 503, 504) and attempt < 2:
                    import time as _t; _t.sleep(2 ** attempt)
                    continue
                print(f"  [ERROR] qwen3vl: {doc_id}: HTTP {r.status_code}: {r.text[:200]}", flush=True)
                return None
            except requests.Timeout:
                if attempt < 2:
                    continue
                raise
    except Exception as e:
        print(f"  [ERROR] qwen3vl: {doc_id}: {type(e).__name__}: {str(e)[:200]}", flush=True)
        return None


def parse_with_textract(pdf_path: Path, doc_id: str):
    """AWS Textract AnalyzeDocument (TABLES + LAYOUT) → markdown via textractor"""
    try:
        import boto3
        from textractor import Textractor
        from textractor.data.constants import TextractFeatures

        os.environ.setdefault("AWS_ACCESS_KEY_ID", os.environ.get("AWS_KEY", ""))
        os.environ.setdefault("AWS_SECRET_ACCESS_KEY", os.environ.get("AWS_SECRET", ""))
        region = os.environ.get("AWS_REGION", "us-east-1")

        extractor = Textractor(region_name=region)
        document = extractor.analyze_document(
            file_source=str(pdf_path),
            features=[TextractFeatures.TABLES, TextractFeatures.LAYOUT],
            save_image=False,
        )
        md = document.to_markdown()
        return md or ""
    except Exception as e:
        print(f"  [ERROR] textract: {doc_id}: {type(e).__name__}: {str(e)[:200]}", flush=True)
        return None


PARSERS = {
    "gemini_flash": parse_with_gemini_flash,
    "gpt54_mini": parse_with_gpt54_mini,
    "marker": parse_with_marker,
    "docling": parse_with_docling,
    "llamaparse_agentic": parse_with_llamaparse_agentic,
    "llamaparse_ce": parse_with_llamaparse_ce,
    "olmocr": parse_with_olmocr,
    "azure_di": parse_with_azure_di,
    "textract": parse_with_textract,
    "reducto": parse_with_reducto,
    "mineru": parse_with_mineru,
    "qwen3vl": parse_with_qwen3vl,
}


def run_one(parser_name, page, counter, total):
    out_dir = OUT_ROOT / parser_name
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{page['doc_id']}.md"
    if out_file.exists() and out_file.stat().st_size > 0:
        with counter['lock']:
            counter['skip'] += 1
        return
    md = PARSERS[parser_name](page['pdf_path'], page['doc_id'])
    with counter['lock']:
        if md:
            out_file.write_text(md, encoding='utf-8')
            counter['ok'] += 1
            n = counter['ok'] + counter['skip'] + counter['fail']
            if n % 25 == 0 or n >= total:
                print(f"  [{parser_name}] {n}/{total} ok={counter['ok']} skip={counter['skip']} fail={counter['fail']}", flush=True)
        else:
            counter['fail'] += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parsers", required=True, help="comma-separated")
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--lang", type=str, default="")
    ap.add_argument("--bucket", type=str, default="")
    args = ap.parse_args()

    pages = load_selections()
    if args.lang:
        pages = [p for p in pages if p["lang"] == args.lang]
    if args.bucket:
        pages = [p for p in pages if p["bucket"] == args.bucket]
    if args.limit:
        pages = pages[:args.limit]
    print(f"Total pages: {len(pages)}", flush=True)

    for pname in args.parsers.split(","):
        pname = pname.strip()
        if pname not in PARSERS:
            print(f"SKIP unknown parser: {pname}")
            continue
        print(f"\n=== {pname} (concurrency={args.concurrency}) ===", flush=True)
        counter = {'ok':0,'skip':0,'fail':0,'lock': threading.Lock()}
        with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            futs = [ex.submit(run_one, pname, p, counter, len(pages)) for p in pages]
            for f in as_completed(futs):
                f.result()
        print(f"[{pname}] DONE ok={counter['ok']} skip={counter['skip']} fail={counter['fail']}", flush=True)


if __name__ == "__main__":
    main()
