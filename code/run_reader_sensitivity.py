#!/usr/bin/env python3
"""Reader sensitivity: compare Gemini 2.5 Flash (primary), Claude Sonnet 4.5,
and GPT-5 mini as readers on the SAME QA subset, judged by GPT-5.4-mini."""
from __future__ import annotations
import os, sys, json, argparse, threading, random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from evaluation.run_rcrr_full import judge_answer

EN_QA = ROOT / "experiments/phase0_wedge/en_qa_subsample.jsonl"
PARSER_OUT = ROOT / "experiments/phase0_wedge/parser_out"
OUT_DIR = ROOT / "experiments/phase0_wedge/reader_sensitivity"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_gemini_flash(question, full_text, lang):
    from google import genai
    from google.genai import types
    import httpx
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"client_args": {"timeout": httpx.Timeout(90.0)}},
    )
    if len(full_text) > 80000:
        full_text = full_text[:80000]
    prompt = (f"Answer concisely based on the document below. If no info, say 'No information'.\n\n"
              f"Document:\n{full_text}\n\nQuestion: {question}\nAnswer:")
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
        return f"[ERROR: {type(e).__name__}: {str(e)[:100]}]"


def read_claude_sonnet(question, full_text, lang):
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    if len(full_text) > 80000:
        full_text = full_text[:80000]
    prompt = (f"Answer concisely based on the document below. If no info, say 'No information'.\n\n"
              f"Document:\n{full_text}\n\nQuestion: {question}\nAnswer:")
    try:
        resp = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=500,
            temperature=0.0,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text.strip()
    except Exception as e:
        return f"[ERROR: {type(e).__name__}: {str(e)[:100]}]"


def read_gpt5_mini(question, full_text, lang):
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=120)
    if len(full_text) > 80000:
        full_text = full_text[:80000]
    prompt = (f"Answer concisely based on the document below. If no info, say 'No information'.\n\n"
              f"Document:\n{full_text}\n\nQuestion: {question}\nAnswer:")
    try:
        resp = client.responses.create(
            model="gpt-5-mini",
            input=[{"role": "user", "content": prompt}],
            reasoning={"effort": "minimal"},
        )
        return resp.output_text.strip()
    except Exception as e:
        return f"[ERROR: {type(e).__name__}: {str(e)[:100]}]"


READERS = {
    "gemini_flash": read_gemini_flash,
    "claude_sonnet": read_claude_sonnet,
    "gpt5_mini": read_gpt5_mini,
}

PARSERS = ["gpt54_mini", "gemini_flash", "llamaparse_agentic", "docling",
           "azure_di", "textract", "reducto"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reader", required=True, choices=list(READERS.keys()))
    ap.add_argument("--sample", type=int, default=400, help="QA count per parser")
    ap.add_argument("--concurrency", type=int, default=6)
    args = ap.parse_args()

    random.seed(42)
    qa = [json.loads(l) for l in open(EN_QA)]
    # Only chart QA for the sensitivity test (most wedge-relevant)
    qa = [q for q in qa if q["bucket"] == "chart"]
    random.shuffle(qa)
    qa = qa[: args.sample]
    print(f"QA per parser: {len(qa)}", flush=True)

    reader_fn = READERS[args.reader]

    for parser in PARSERS:
        out_path = OUT_DIR / f"{args.reader}__{parser}.jsonl"
        done_keys = set()
        if out_path.exists():
            for line in open(out_path):
                try: done_keys.add(json.loads(line)["task_id"])
                except: pass
        pending = [q for q in qa if q["task_id"] not in done_keys]
        if not pending:
            print(f"[{args.reader}/{parser}] already done", flush=True)
            continue

        parser_dir = PARSER_OUT / parser
        md_cache = {}
        def get_md(doc_id):
            if doc_id in md_cache: return md_cache[doc_id]
            f = parser_dir / f"{doc_id}.md"
            t = f.read_text(encoding="utf-8", errors="replace") if f.exists() else None
            md_cache[doc_id] = t
            return t

        lock = threading.Lock()
        out_f = open(out_path, "a")
        done = [0, 0]

        def worker(q):
            md = get_md(q["doc_id"])
            if md is None: return
            ans = reader_fn(q["question"], md, q["lang"])
            j = judge_answer(q["question"], q["reference_answer"], ans, q["lang"])
            rec = {
                "task_id": q["task_id"], "doc_id": q["doc_id"],
                "reader": args.reader, "parser": parser,
                "bucket": q["bucket"], "score": j["score"], "answer": ans[:200],
            }
            with lock:
                out_f.write(json.dumps(rec, ensure_ascii=False) + "\n"); out_f.flush()
                if j["score"] >= 0: done[0] += 1
                else: done[1] += 1

        try:
            with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
                futs = [ex.submit(worker, q) for q in pending]
                for f in as_completed(futs):
                    f.result()
        finally:
            out_f.close()
        print(f"[{args.reader}/{parser}] ok={done[0]} fail={done[1]}", flush=True)

    # Summary
    from collections import defaultdict
    agg = defaultdict(list)
    for f in OUT_DIR.glob(f"{args.reader}__*.jsonl"):
        for line in open(f):
            r = json.loads(line)
            if r["score"] in (0,1,2):
                agg[r["parser"]].append(r["score"]/2.0)
    print(f"\n=== {args.reader} chart RCRR ===")
    for p in PARSERS:
        v = agg.get(p, [])
        if v: print(f"  {p:22s} n={len(v):3d} mean={sum(v)/len(v):.3f}")


if __name__ == "__main__":
    main()
