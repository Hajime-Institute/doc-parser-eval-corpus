#!/usr/bin/env python3
"""Human-proxy judge: use Claude Opus 4.6 as a high-capability reference judge
on a random 100-QA sample. Measures human-proxy κ with GPT-5.4-mini primary judge.
"""
from __future__ import annotations
import os, json, random, threading, argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
CLAUDE_FILE = ROOT / "experiments/phase0_wedge/claude_judge/claude_scores.jsonl"
OUT_PATH = ROOT / "experiments/phase0_wedge/human_proxy_judge.jsonl"

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

PROMPT = """You are a meticulous evaluator for a document QA benchmark, acting as a human reference annotator.  Take your time; be strict.

Question: {question}
Reference answer: {reference}
Candidate answer: {candidate}

## Scoring
- **2 (correct)**: Candidate contains substantially the same information as the reference.  Minor formatting, unit, or wording differences are OK as long as the numerical or factual content matches.
- **1 (partial)**: Related information but incomplete or partially wrong (e.g., right value but wrong unit; right category but wrong number).
- **0 (wrong)**: Unrelated, "no information", or materially different from the reference.

Think carefully, then output SCORE=N (N in {{0,1,2}}) on the final line."""


def opus_judge(question, reference, candidate):
    import anthropic, re
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    try:
        resp = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=600,
            temperature=0.0,
            messages=[{"role": "user", "content": PROMPT.format(
                question=question, reference=reference, candidate=candidate)}],
        )
        text = resp.content[0].text.strip()
        m = re.search(r"SCORE\s*=\s*(\d)", text)
        if m:
            return {"score": min(int(m.group(1)), 2), "reason": text[:300]}
        return {"score": -1, "reason": text[:300]}
    except Exception as e:
        return {"score": -1, "reason": f"{type(e).__name__}: {str(e)[:160]}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--concurrency", type=int, default=4)
    args = ap.parse_args()

    random.seed(42)
    tasks = [json.loads(l) for l in open(CLAUDE_FILE)]
    # Sample with balanced parser coverage
    from collections import defaultdict
    by_parser = defaultdict(list)
    for t in tasks:
        by_parser[t["parser"]].append(t)
    per_parser = args.n // len(by_parser)
    sample = []
    for p, ts in by_parser.items():
        random.shuffle(ts)
        sample.extend(ts[:per_parser])
    print(f"Sampled {len(sample)} QA across {len(by_parser)} parsers")

    done_keys = set()
    if OUT_PATH.exists():
        for line in open(OUT_PATH):
            try: done_keys.add(json.loads(line)["task_id"] + "::" + json.loads(line)["parser"])
            except: pass
    pending = [t for t in sample if (t["task_id"]+"::"+t["parser"]) not in done_keys]
    print(f"Pending: {len(pending)}")

    lock = threading.Lock()
    out_f = open(OUT_PATH, "a")
    done = [0, 0]

    def worker(t):
        r = opus_judge(t["question"], t["reference"], t["answer"])
        rec = {
            "task_id": t["task_id"], "parser": t["parser"],
            "lang": t.get("lang","en"), "bucket": t.get("bucket",""),
            "gpt_score": t["gpt_score"], "claude_score": t["claude_score"],
            "opus_score": r["score"], "opus_reason": r["reason"],
        }
        with lock:
            out_f.write(json.dumps(rec, ensure_ascii=False) + "\n"); out_f.flush()
            if r["score"] >= 0: done[0] += 1
            else: done[1] += 1

    try:
        with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
            futs = [ex.submit(worker, t) for t in pending]
            for f in as_completed(futs):
                f.result()
    finally:
        out_f.close()

    # Compute κ
    rows = [json.loads(l) for l in open(OUT_PATH)]
    rows = [r for r in rows if r["opus_score"] >= 0]
    n = len(rows)
    from collections import Counter
    def kappa(a_key, b_key):
        a = [r[a_key] for r in rows]; b = [r[b_key] for r in rows]
        if n == 0: return (0,0)
        agree = sum(1 for x,y in zip(a,b) if x==y) / n
        ad = Counter(a); bd = Counter(b)
        pe = sum((ad[c]/n)*(bd[c]/n) for c in [0,1,2])
        return ((agree - pe) / (1 - pe) if pe < 1 else 0.0), agree
    print(f"\nN={n}")
    for a,b in [("opus_score","gpt_score"),("opus_score","claude_score")]:
        k, ag = kappa(a,b)
        print(f"  {a:12s} vs {b:12s}: agree={ag:.3f} kappa={k:.3f}")


if __name__ == "__main__":
    main()
