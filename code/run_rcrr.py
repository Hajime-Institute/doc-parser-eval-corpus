#!/usr/bin/env python3
"""
Phase 0 Wedge: RCRR_full evaluation.

For each (parser, page, QA): read parser output (full), ask Gemini Flash to
answer the question, then judge with GPT-5.4-mini. Outputs per-QA jsonl.
"""
from __future__ import annotations
import os, sys, json, argparse, threading, re, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from evaluation.run_rcrr_full import judge_answer


def answer_from_full_doc(question: str, full_text: str, lang: str) -> str:
    """Thread-safe reader: Gemini Flash with httpx timeout (no SIGALRM)."""
    from google import genai
    from google.genai import types
    import httpx
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"client_args": {"timeout": httpx.Timeout(90.0)}},
    )
    if len(full_text) > 80000:
        full_text = full_text[:80000]
    if lang == "jp":
        prompt = f"以下のドキュメントに基づいて質問に簡潔に回答してください。情報がなければ「情報なし」と回答。\n\nドキュメント:\n{full_text}\n\n質問: {question}\n回答:"
    else:
        prompt = f"Answer concisely based on the document below. If no info, say 'No information'.\n\nDocument:\n{full_text}\n\nQuestion: {question}\nAnswer:"
    try:
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=500,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        return (resp.text or "").strip()
    except Exception as e:
        return f"[ERROR: {type(e).__name__}: {str(e)[:100]}]"

PARSER_OUT_ROOT = ROOT / "experiments/phase0_wedge/parser_out"
QA_FILES = {
    "jp": ROOT / "experiments/phase0_wedge/jp_qa_subsample.jsonl",
    "en": ROOT / "experiments/phase0_wedge/en_qa_subsample.jsonl",
}
OUT_DIR = ROOT / "experiments/phase0_wedge/rcrr"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_all_qa():
    rows = []
    for lang, path in QA_FILES.items():
        if not path.exists():
            print(f"[WARN] QA file missing: {path}")
            continue
        with open(path) as f:
            for line in f:
                rows.append(json.loads(line))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parser", required=True)
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--lang", type=str, default="", help="jp, en, or both")
    args = ap.parse_args()

    qa = load_all_qa()
    if args.lang:
        qa = [q for q in qa if q["lang"] == args.lang]
    if args.limit:
        qa = qa[: args.limit]
    print(f"Total QA: {len(qa)}", flush=True)

    parser_dir = PARSER_OUT_ROOT / args.parser
    if not parser_dir.exists():
        print(f"[ERROR] parser dir missing: {parser_dir}")
        return

    out_path = OUT_DIR / f"{args.parser}.jsonl"
    done_keys = set()
    if out_path.exists():
        with open(out_path) as f:
            for line in f:
                try:
                    d = json.loads(line)
                    done_keys.add(d["task_id"])
                except Exception:
                    pass
    pending = [q for q in qa if q["task_id"] not in done_keys]
    print(f"Pending: {len(pending)} / Done: {len(done_keys)}", flush=True)

    # Cache parser outputs per doc_id
    md_cache = {}

    def get_md(doc_id):
        if doc_id in md_cache:
            return md_cache[doc_id]
        md_file = parser_dir / f"{doc_id}.md"
        if md_file.exists():
            txt = md_file.read_text(encoding="utf-8", errors="replace")
        else:
            txt = None
        md_cache[doc_id] = txt
        return txt

    write_lock = threading.Lock()
    done = [0, 0]  # ok, fail

    def worker(q):
        doc_id = q["doc_id"]
        md = get_md(doc_id)
        if md is None:
            return None
        ans = answer_from_full_doc(q["question"], md, q["lang"])
        judge = judge_answer(q["question"], q["reference_answer"], ans, q["lang"])
        out = {
            "task_id": q["task_id"],
            "doc_id": doc_id,
            "parser": args.parser,
            "lang": q["lang"],
            "bucket": q["bucket"],
            "level": q["level"],
            "question": q["question"],
            "reference": q["reference_answer"],
            "answer": ans,
            "score": judge["score"],
            "judge_reason": judge["reason"],
        }
        return out

    out_f = open(out_path, "a")
    try:
        with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            futs = [ex.submit(worker, q) for q in pending]
            for fut in as_completed(futs):
                r = fut.result()
                with write_lock:
                    if r is None:
                        done[1] += 1
                    else:
                        out_f.write(json.dumps(r, ensure_ascii=False) + "\n")
                        out_f.flush()
                        done[0] += 1
                        n = sum(done)
                        if n % 100 == 0:
                            print(f"  {n}/{len(pending)} ok={done[0]} skip={done[1]}", flush=True)
    finally:
        out_f.close()

    print(f"DONE {args.parser}: ok={done[0]} skip={done[1]}")


if __name__ == "__main__":
    main()
