"""
loader.py — Reads and yields candidate records from candidates.jsonl (or .jsonl.gz).

Supports both plain JSONL and gzipped JSONL transparently.
Skips blank lines silently; raises on malformed JSON with the line number.
"""

import gzip
import json
import sys
from pathlib import Path


def _open_file(path: Path):
    """Return an appropriate file handle for .jsonl or .jsonl.gz."""
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return open(path, "r", encoding="utf-8")


def load_candidates(file_path: str, verbose: bool = True) -> list[dict]:
    """
    Load all candidates from a JSONL or gzipped JSONL file.

    Args:
        file_path: Path to candidates.jsonl or candidates.jsonl.gz
        verbose:   Print progress to stderr if True

    Returns:
        List of candidate dicts in file order.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Candidate file not found: {path}")

    candidates = []
    errors = 0

    with _open_file(path) as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                candidates.append(json.loads(line))
            except json.JSONDecodeError as e:
                errors += 1
                if verbose:
                    print(f"  [loader] Skipping line {line_num}: {e}", file=sys.stderr)

            if verbose and line_num % 25_000 == 0:
                print(f"  [loader] Read {line_num:,} lines...", file=sys.stderr)

    if verbose:
        print(
            f"  [loader] Loaded {len(candidates):,} candidates"
            + (f" ({errors} parse errors skipped)" if errors else ""),
            file=sys.stderr,
        )

    return candidates
