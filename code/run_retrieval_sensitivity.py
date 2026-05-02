#!/usr/bin/env python3
"""
Exp B: retrieval sensitivity.  For each (chunk_size, top_k) combo, recompute
RCRR_chunk on the wedge corpus for each parser, and check whether the
parser ranking remains stable across configurations.
"""
from __future__ import annotations
import os, sys, json, threading, argparse, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from evaluation.run_rcrr_full import judge_answer

PARSER_OUT = ROOT / "experiments/phase0_wedge/parser_out"
EN_QA = ROOT / "experiments/phase0_wedge/en_qa_subsample.jsonl"
OUT_DIR = ROOT / "experiments/phase0_wedge/retrieval_sensitivity"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Configurations to test
CONFIGS = [
    {"chunk_size": 500,  "top_k": 3},
    {"chunk_size": 500,  "top_k": 10},
    {"chunk_size": 1500, "top_k": 3},
    {"chunk_size": 1500, "top_k": 10},
    {"chunk_size": 3000, "top_k": 3},
]

PARSERS = ["gpt54_mini", "gemini_flash", "llamaparse_agentic", "docling"]


def simple_chunk(text: str, max_chars: int, overlap: int = 100):
    """Heading-aware chunker fallback: split on headings then break by chars."""
    sections = re.split(r'(?=^#{1,3}\s)', text, flags=re.MULTILINE)
    chunks = []
    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        if len(sec) <= max_chars:
            chunks.append(sec)
        else:
            # character-window split with overlap
            step = max(max_chars - overlap, 1)
            for i in range(0, len(sec), step):
                chunks.append(sec[i:i+max_chars])
    return chunks if chunks else [text[:max_chars]]


class Retriever:
    _model = None
    @classmethod
    def get_model(cls):
        if cls._model is None:
            import torch
            from sentence_transformers import SentenceTransformer
            device = "cpu"
            cls._model = SentenceTransformer("intfloat/multilingual-e5-small", device=device)
        return cls._model
    @classmethod
    def retrieve(cls, chunks, query, top_k):
        import numpy as np
        m = cls.get_model()
        if not chunks:
            return []
        c_emb = m.encode([f"passage: {c}" for c in chunks], normalize_embeddings=True, show_progress_bar=False)
        q_emb = m.encode([f"query: {query}"], normalize_embeddings=True)
        scores = (np.array(c_emb) @ np.array(q_emb).T).flatten()
        idx = scores.argsort()[::-1][:top_k]
        return [chunks[i] for i in idx]


def read_from_chunks(question, retrieved_chunks, lang):
    from google import genai
    from google.genai import types
    import httpx
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"client_args": {"timeout": httpx.Timeout(90.0)}},
    )
    ctx = "\n\n".join(retrieved_chunks)[:50000]
    if lang == "jp":
        prompt = f"以下のコンテキストのみに基づいて質問に簡潔に回答してください。情報がなければ「情報なし」と回答。\n\nコンテキスト:\n{ctx}\n\n質問: {question}\n回答:"
    else:
        prompt = f"Answer concisely based only on the context below. If no info, say 'No information'.\n\nContext:\n{ctx}\n\nQuestion: {question}\nAnswer:"
    try:
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0, max_output_tokens=500,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        return (resp.text or "").strip()
    except Exception as e:
        return f"[ERROR: {type(e).__name__}]"


def evaluate_config(parser, chunk_size, top_k, qa_items, concurrency):
    out_path = OUT_DIR / f"{parser}_cs{chunk_size}_k{top_k}.jsonl"
    done_ids = set()
    if out_path.exists():
        for line in open(out_path):
            try: done_ids.add(json.loads(line)["task_id"])
            except: pass
    pending = [q for q in qa_items if q["task_id"] not in done_ids]
    if not pending:
        return

    # cache chunks per doc
    chunk_cache = {}

    def get_chunks(doc_id):
        if doc_id in chunk_cache:
            return chunk_cache[doc_id]
        md_file = PARSER_OUT / parser / f"{doc_id}.md"
        if not md_file.exists():
            chunk_cache[doc_id] = None
            return None
        md = md_file.read_text(encoding="utf-8", errors="replace")
        chunks = simple_chunk(md, chunk_size)
        chunk_cache[doc_id] = chunks
        return chunks

    lock = threading.Lock()
    out_f = open(out_path, "a")
    done = [0, 0]

    def worker(q):
        chunks = get_chunks(q["doc_id"])
        if chunks is None:
            return
        retrieved = Retriever.retrieve(chunks, q["question"], top_k)
        ans = read_from_chunks(q["question"], retrieved, q["lang"])
        j = judge_answer(q["question"], q["reference_answer"], ans, q["lang"])
        rec = {
            "task_id": q["task_id"],
            "doc_id": q["doc_id"],
            "parser": parser,
            "bucket": q["bucket"],
            "chunk_size": chunk_size,
            "top_k": top_k,
            "score": j["score"],
        }
        with lock:
            out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out_f.flush()
            if j["score"] >= 0: done[0] += 1
            else: done[1] += 1

    try:
        with ThreadPoolExecutor(max_workers=concurrency) as ex:
            futs = [ex.submit(worker, q) for q in pending]
            for f in as_completed(futs):
                f.result()
    finally:
        out_f.close()
    print(f"  [{parser} cs={chunk_size} k={top_k}] ok={done[0]} fail={done[1]}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=1000, help="QA per parser per config")
    ap.add_argument("--concurrency", type=int, default=6)
    args = ap.parse_args()

    # Load EN QA subsample (already 20/page × 300 pages = 6000 per parser)
    qa = [json.loads(l) for l in open(EN_QA)]
    # Use seeded random subsample per parser for speed
    import random
    random.seed(42)
    random.shuffle(qa)
    qa = qa[: args.sample]
    print(f"QA per parser per config: {len(qa)}")

    # Pre-load retriever in main thread to avoid torch meta-tensor issue in workers
    print("Loading sentence-transformer model on CPU...")
    Retriever.get_model()

    for parser in PARSERS:
        print(f"\n=== {parser} ===")
        for cfg in CONFIGS:
            evaluate_config(parser, cfg["chunk_size"], cfg["top_k"], qa, args.concurrency)

    # Summary
    print("\n=== Summary: RCRR_chunk per (parser, config) ===")
    agg = defaultdict(list)
    for f in OUT_DIR.glob("*.jsonl"):
        for line in open(f):
            r = json.loads(line)
            if r["score"] in (0,1,2):
                agg[(r["parser"], r["chunk_size"], r["top_k"], r["bucket"])].append(r["score"]/2.0)
    header = "parser               cs    k  chart    table"
    print(header)
    for parser in PARSERS:
        for cfg in CONFIGS:
            c = agg.get((parser, cfg["chunk_size"], cfg["top_k"], "chart"), [])
            t = agg.get((parser, cfg["chunk_size"], cfg["top_k"], "table"), [])
            cm = sum(c)/len(c) if c else 0
            tm = sum(t)/len(t) if t else 0
            print(f"  {parser:20s} {cfg['chunk_size']:4d} {cfg['top_k']:3d}  {cm:.3f}   {tm:.3f}")


if __name__ == "__main__":
    main()
