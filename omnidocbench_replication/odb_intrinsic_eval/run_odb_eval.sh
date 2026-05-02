#!/bin/bash
# Run ODB eval for our 6 parsers and save per-parser results
set -e
cd /tmp/OmniDocBench
PY=<ANON_ROOT>/.venv/bin/python
PARSER_BASE="<ANON_ROOT>/experiments/omnidocbench/parser_out"
OUT_DIR="/tmp/odb_eval_results"
mkdir -p "$OUT_DIR"

for parser in azure_di gemini_flash gpt54_mini llamaparse_ce llamaparse_agentic docling; do
  echo "=== $parser ==="
  if [ -f "$OUT_DIR/${parser}_summary.json" ]; then
    echo "  already done, skipping"
    continue
  fi
  sed "s|PARSER_OUT_PLACEHOLDER|${PARSER_BASE}/${parser}|g" configs/our_eval.yaml > /tmp/odb_cfg_${parser}.yaml
  rm -rf result/
  PYTHONPATH=. "$PY" pdf_validation.py --config /tmp/odb_cfg_${parser}.yaml > "$OUT_DIR/${parser}.log" 2>&1 || echo "FAILED $parser"
  # ODB names output as <parser>_quick_match_run_summary.json based on prediction dir basename
  if [ -f "result/${parser}_quick_match_run_summary.json" ]; then
    cp "result/${parser}_quick_match_run_summary.json" "$OUT_DIR/${parser}_summary.json"
    echo "$parser done"
  else
    found=$(ls result/*_run_summary.json 2>/dev/null | head -1)
    if [ -n "$found" ]; then
      cp "$found" "$OUT_DIR/${parser}_summary.json"
      echo "$parser done (via fallback)"
    else
      echo "$parser missing summary"
    fi
  fi
done
echo "ALL DONE"
