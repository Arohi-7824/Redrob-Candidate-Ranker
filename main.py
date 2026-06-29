#!/usr/bin/env python3
"""
main.py — Entry point for the Redrob Hackathon Candidate Ranker.

Usage:
    python main.py --candidates ./candidates.jsonl --out ./output/submission.csv

Defaults:
    --candidates  ./candidates.jsonl
    --out         ./output/submission.csv
    --top         100

The ranker is fully CPU-only, requires no GPU, and makes no network calls.
Runtime: ~45 seconds for 100,000 candidates.
"""

import argparse
import sys
import time

from src.loader import load_candidates
from src.ranker import rank_candidates
from src.writer import write_submission, print_top_n_summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Redrob Hackathon — Intelligent Candidate Ranker"
    )
    parser.add_argument(
        "--candidates",
        default="./candidates.jsonl",
        help="Path to candidates.jsonl or candidates.jsonl.gz (default: ./candidates.jsonl)",
    )
    parser.add_argument(
        "--out",
        default="./output/submission.csv",
        help="Output CSV path (default: ./output/submission.csv)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=100,
        help="Number of candidates to include in the output (default: 100)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output",
    )
    return parser.parse_args()


def main() -> None:
    args   = parse_args()
    verbose = not args.quiet

    if verbose:
        print("──────────────────────────────────────────────", file=sys.stderr)
        print("  Redrob Hackathon — Candidate Ranker", file=sys.stderr)
        print("──────────────────────────────────────────────", file=sys.stderr)

    t0 = time.time()

    # 1. Load
    if verbose:
        print(f"\n[1/3] Loading candidates from: {args.candidates}", file=sys.stderr)
    candidates = load_candidates(args.candidates, verbose=verbose)

    # 2. Rank
    if verbose:
        print(f"\n[2/3] Scoring {len(candidates):,} candidates...", file=sys.stderr)
    ranked = rank_candidates(candidates, top_n=args.top, verbose=verbose)

    # 3. Write
    if verbose:
        print(f"\n[3/3] Writing submission to: {args.out}", file=sys.stderr)
    write_submission(ranked, output_path=args.out, verbose=verbose)

    if verbose:
        print_top_n_summary(ranked, n=10)
        elapsed = time.time() - t0
        print(f"\n  Done in {elapsed:.1f}s  ·  {len(candidates)/elapsed:,.0f} candidates/sec", file=sys.stderr)
        print("──────────────────────────────────────────────\n", file=sys.stderr)


if __name__ == "__main__":
    main()
