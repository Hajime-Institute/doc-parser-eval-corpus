#!/usr/bin/env python3
"""4c: Claude 4.5 Sonnet cross-judge on existing RCRR outputs.

Samples a subset of (parser, QA) records from phase0_wedge/rcrr/*.jsonl and
re-judges the parser's answer with Claude. Computes Cohen κ with the GPT judge.
"""
from __future__ import annotations
import os, json, argparse, threading, random, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[2]
RCRR_DIR = ROOT / "experiments/phase0_wedge/rcrr"
OUT_DIR = ROOT / "experiments/phase0_wedge/claude_judge"
OUT_DIR.mkdir(parents=True, exist_ok=True)

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

PROMPT_EN = """You are a strict evaluator for a financial document QA benchmark.

Question: {question}
Reference answer: {reference}
Candidate answer: {candidate}

## Scoring
- **2 (correct)**: Candidate contains substantially the same information as the reference.
- **1 (partial)**: Related information but incomplete or partially wrong.
- **0 (wrong)**: Unrelated, "no information", or completely different.

Analyze briefly, then output SCORE=N (N = 0, 1, or 2) on the final line."""


def claude_judge(question, reference, candidate):
    import anthropic
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    try:
        resp = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=400,
            temperature=0.0,
            messages=[{"role": "user", "content": PROMPT_EN.format(
                question=question, reference=reference, candidate=candidate
            )}],
        )
        text = resp.content[0].text.strip()
        import re
        m = re.search(r"SCORE\s*=\s*(\d)", text)
        if m:
            return {"score": min(int(m.group(1)), 2), "reason": text[:200]}
        return {"score": -1, "reason": text[:200]}
    except Exception as e:
        return {"score": -1, "reason": f"{type(e).__name__}: {str(e)[:160]}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parsers", default="docling,gemini_flash,gpt54_mini,llamaparse_agentic")
    ap.add_argument("--n-per-parser", type=int, default=200)
    ap.add_argument("--concurrency", type=int, default=6)
    args = ap.parse_args()

    random.seed(42)
    tasks = []
    for parser in args.parsers.split(","):
        f = RCRR_DIR / f"{parser}.jsonl"
        if not f.exists():
            continue
        rows = [json.loads(l) for l in open(f)]
        rows = [r for r in rows if r.get("lang") == "en" and r.get("score") in (0, 1, 2)]
        random.shuffle(rows)
        tasks.extend(rows[: args.n_per_parser])
    print(f"Total judge tasks: {len(tasks)}")

    out_path = OUT_DIR / "claude_scores.jsonl"
    done_keys = set()
    if out_path.exists():
        for line in open(out_path):
            try: done_keys.add(json.loads(line)["task_id"] + "::" + json.loads(line)["parser"])
            except: pass
    pending = [t for t in tasks if (t["task_id"] + "::" + t["parser"]) not in done_keys]
    print(f"Pending: {len(pending)}")

    lock = threading.Lock()
    out_f = open(out_path, "a")
    done = [0, 0]

    def worker(t):
        r = claude_judge(t["question"], t["reference"], t["answer"])
        rec = {
            "task_id": t["task_id"],
            "parser": t["parser"],
            "lang": t["lang"],
            "bucket": t["bucket"],
            "question": t["question"],
            "reference": t["reference"],
            "answer": t["answer"],
            "gpt_score": t["score"],
            "claude_score": r["score"],
            "claude_reason": r["reason"],
        }
        with lock:
            out_f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out_f.flush()
            if r["score"] >= 0:
                done[0] += 1
            else:
                done[1] += 1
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

    # Compute Cohen kappa
    rows = [json.loads(l) for l in open(out_path) if 'claude_score' in l]
    rows = [r for r in rows if r["claude_score"] >= 0 and r["gpt_score"] >= 0]
    if not rows:
        print("No valid pairs")
        return

    from collections import Counter
    n = len(rows)
    agree = sum(1 for r in rows if r["gpt_score"] == r["claude_score"])
    po = agree / n
    gpt_dist = Counter(r["gpt_score"] for r in rows)
    clu_dist = Counter(r["claude_score"] for r in rows)
    pe = sum((gpt_dist[c] / n) * (clu_dist[c] / n) for c in [0, 1, 2])
    kappa = (po - pe) / (1 - pe) if pe < 1 else 0.0
    print(f"\nN={n}, agreement={po:.3f}, kappa={kappa:.3f}")
    # Binary collapse (2 vs not-2)
    gpt_bin = [1 if r["gpt_score"] == 2 else 0 for r in rows]
    clu_bin = [1 if r["claude_score"] == 2 else 0 for r in rows]
    agree2 = sum(1 for g, c in zip(gpt_bin, clu_bin) if g == c) / n
    g1 = sum(gpt_bin) / n; c1 = sum(clu_bin) / n
    pe2 = g1 * c1 + (1 - g1) * (1 - c1)
    kappa2 = (agree2 - pe2) / (1 - pe2) if pe2 < 1 else 0.0
    print(f"Binary (2 vs other): agreement={agree2:.3f}, kappa={kappa2:.3f}")

    # Per-parser kappa
    from collections import defaultdict
    by_p = defaultdict(list)
    for r in rows:
        by_p[r["parser"]].append(r)
    print("\nPer-parser kappa (3-class):")
    for p, pr in by_p.items():
        n = len(pr)
        agree = sum(1 for r in pr if r["gpt_score"] == r["claude_score"]) / n
        gd = Counter(r["gpt_score"] for r in pr)
        cd = Counter(r["claude_score"] for r in pr)
        pe = sum((gd[c] / n) * (cd[c] / n) for c in [0, 1, 2])
        k = (agree - pe) / (1 - pe) if pe < 1 else 0.0
        print(f"  {p:22s} n={n:3d} agree={agree:.3f} kappa={k:.3f}")


if __name__ == "__main__":
    main()
