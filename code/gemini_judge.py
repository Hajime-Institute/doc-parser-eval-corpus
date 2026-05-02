#!/usr/bin/env python3
"""4c-2: Gemini 3 Pro judge on the same 800-QA subset used for Claude cross-judge."""
from __future__ import annotations
import os, json, threading, argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
CLAUDE_FILE = ROOT / "experiments/phase0_wedge/claude_judge/claude_scores.jsonl"
OUT_DIR = ROOT / "experiments/phase0_wedge/gemini_judge"
OUT_DIR.mkdir(parents=True, exist_ok=True)

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

PROMPT_EN = """You are a strict evaluator for a document QA benchmark.

Question: {question}
Reference answer: {reference}
Candidate answer: {candidate}

## Scoring
- **2 (correct)**: Candidate contains substantially the same information as the reference.
- **1 (partial)**: Related information but incomplete or partially wrong.
- **0 (wrong)**: Unrelated, "no information", or completely different.

Analyze briefly, then output SCORE=N (N = 0, 1, or 2) on the final line."""


def gemini_judge(question, reference, candidate):
    from google import genai
    from google.genai import types
    import httpx, re
    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"client_args": {"timeout": httpx.Timeout(60.0)}},
    )
    try:
        resp = client.models.generate_content(
            model="gemini-3-pro-preview",
            contents=PROMPT_EN.format(question=question, reference=reference, candidate=candidate),
            config=types.GenerateContentConfig(
                temperature=0.0, max_output_tokens=400,
            ),
        )
        text = (resp.text or "").strip()
        m = re.search(r"SCORE\s*=\s*(\d)", text)
        if m:
            return {"score": min(int(m.group(1)), 2), "reason": text[:200]}
        return {"score": -1, "reason": text[:200]}
    except Exception as e:
        return {"score": -1, "reason": f"{type(e).__name__}: {str(e)[:140]}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--concurrency", type=int, default=6)
    args = ap.parse_args()

    tasks = [json.loads(l) for l in open(CLAUDE_FILE)]
    print(f"Total QA: {len(tasks)}")
    out_path = OUT_DIR / "gemini_scores.jsonl"
    done_keys = set()
    if out_path.exists():
        for line in open(out_path):
            try: done_keys.add(json.loads(line)["task_id"] + "::" + json.loads(line)["parser"])
            except: pass
    pending = [t for t in tasks if (t["task_id"]+"::"+t["parser"]) not in done_keys]
    print(f"Pending: {len(pending)}")

    lock = threading.Lock()
    out_f = open(out_path, "a")
    done = [0, 0]

    def worker(t):
        r = gemini_judge(t["question"], t["reference"], t["answer"])
        rec = {
            "task_id": t["task_id"], "parser": t["parser"],
            "lang": t.get("lang","en"), "bucket": t.get("bucket",""),
            "gpt_score": t["gpt_score"], "claude_score": t["claude_score"],
            "gemini_score": r["score"], "gemini_reason": r["reason"],
        }
        with lock:
            out_f.write(json.dumps(rec, ensure_ascii=False) + "\n"); out_f.flush()
            if r["score"] >= 0: done[0] += 1
            else: done[1] += 1
            n = sum(done)
            if n % 50 == 0:
                print(f"  {n}/{len(pending)} ok={done[0]} fail={done[1]}", flush=True)

    try:
        with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            futs = [ex.submit(worker, t) for t in pending]
            for f in as_completed(futs):
                f.result()
    finally:
        out_f.close()

    # 3-way kappa
    rows = [json.loads(l) for l in open(out_path)]
    rows = [r for r in rows if all(r[f"{j}_score"] >= 0 for j in ["gpt","claude","gemini"])]
    n = len(rows)
    print(f"\nValid 3-way pairs: {n}")
    from collections import Counter
    def kappa(a_key, b_key):
        a = [r[a_key] for r in rows]; b = [r[b_key] for r in rows]
        agree = sum(1 for x,y in zip(a,b) if x==y) / n
        ad = Counter(a); bd = Counter(b)
        pe = sum((ad[c]/n)*(bd[c]/n) for c in [0,1,2])
        return (agree - pe) / (1 - pe) if pe < 1 else 0.0, agree
    for a,b in [("gpt_score","claude_score"),("gpt_score","gemini_score"),("claude_score","gemini_score")]:
        k, ag = kappa(a,b)
        print(f"  {a} vs {b}: agree={ag:.3f} kappa={k:.3f}")
    # unanimous rate
    unan = sum(1 for r in rows if r["gpt_score"]==r["claude_score"]==r["gemini_score"]) / n
    print(f"  3-way unanimous: {unan:.3f}")


if __name__ == "__main__":
    main()
