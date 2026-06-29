"""
writer.py — Writes the ranked top-100 list to a submission-spec-compliant CSV.

Output format (per submission_spec.md sections 2-3):
  Row 1:    header — candidate_id,rank,score,reasoning
  Rows 2-101: exactly 100 data rows
  Encoding: UTF-8
  Scores:   non-increasing by rank
  Tie-break: candidate_id ascending for equal scores

Usage:
  from src.writer import write_submission
  write_submission(ranked, output_path="submission.csv")
"""

import csv
import sys
from pathlib import Path
from src.reasoning import build_reasoning


HEADER = ["candidate_id", "rank", "score", "reasoning"]


def write_submission(
    ranked: list,
    output_path: str,
    verbose: bool = True,
) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Build rows first, then re-sort on formatted score string to guarantee
    # the validator's tie-break rule (candidate_id ascending on equal scores)
    rows = []
    for score, candidate, components in ranked:
        cid       = candidate.get("candidate_id", "UNKNOWN")
        reasoning = build_reasoning(candidate, score, components)
        rows.append((f"{score:.4f}", cid, reasoning))

    rows.sort(key=lambda r: (-float(r[0]), r[1]))

    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for rank, (score_str, cid, reasoning) in enumerate(rows, 1):
            writer.writerow([cid, rank, score_str, reasoning])

    if verbose:
        print(f"  [writer] Submission written → {path}", file=sys.stderr)


def print_top_n_summary(ranked: list, n: int = 10) -> None:
    """Print a human-readable summary of the top-N candidates to stderr."""
    print(f"\n── Top {n} Candidates ──────────────────────────────────────────", file=sys.stderr)
    for rank, (score, candidate, components) in enumerate(ranked[:n], 1):
        p = candidate.get("profile", {})
        print(
            f"  #{rank:>3}  {candidate['candidate_id']}"
            f"  {p.get('current_title', 'N/A'):<30}"
            f"  {p.get('years_of_experience', 0):.1f}yr"
            f"  @ {p.get('current_company', 'N/A'):<20}"
            f"  [{p.get('location', '')}, {p.get('country', '')}]"
            f"  score={score:.4f}",
            file=sys.stderr,
        )
    print("────────────────────────────────────────────────────────────────", file=sys.stderr)
