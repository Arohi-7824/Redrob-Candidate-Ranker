"""
ranker.py — Combines all scoring components into a single composite score
and produces the final ranked list of candidates.

Scoring pipeline per candidate:
  1. Honeypot check         → assign HONEYPOT_SCORE and skip if flagged
  2. Six component scores   → each returns float in [0.0, 1.0]
  3. Weighted sum           → composite score using WEIGHTS from config
  4. Sort descending        → tie-break by candidate_id ascending (spec rule)
  5. Top-100 selection      → return list of (score, candidate, components)

This module has no I/O — it takes a list of dicts and returns a ranked list.
"""

import sys
from src.config import WEIGHTS, HONEYPOT_SCORE
from src.honeypot import is_honeypot
from src.scorers import (
    score_title,
    score_skills,
    score_career,
    score_experience,
    score_education,
    score_behavioral,
)


def _score_one(candidate: dict) -> tuple[float, dict]:
    """
    Score a single candidate.

    Returns:
        (composite_score, component_scores_dict)
    """
    if is_honeypot(candidate):
        return HONEYPOT_SCORE, {"honeypot": True}

    components = {
        "title":      score_title(candidate),
        "skills":     score_skills(candidate),
        "career":     score_career(candidate),
        "experience": score_experience(candidate),
        "education":  score_education(candidate),
        "behavioral": score_behavioral(candidate),
    }

    composite = sum(WEIGHTS[k] * v for k, v in components.items())
    return composite, components


def rank_candidates(
    candidates: list[dict],
    top_n: int = 100,
    verbose: bool = True,
) -> list[tuple[float, dict, dict]]:
    """
    Score all candidates and return the top-N ranked list.

    Args:
        candidates: Raw candidate dicts from loader.load_candidates()
        top_n:      How many to return (default 100 per spec)
        verbose:    Print progress to stderr

    Returns:
        List of (score, candidate_dict, component_scores) tuples,
        sorted by score descending, then candidate_id ascending on ties.
    """
    scored = []
    total = len(candidates)

    for i, candidate in enumerate(candidates):
        if verbose and i % 10_000 == 0 and i > 0:
            print(f"  [ranker] Scored {i:,}/{total:,}...", file=sys.stderr)

        try:
            score, components = _score_one(candidate)
        except Exception as e:
            # Never crash the pipeline — assign floor score
            score = HONEYPOT_SCORE
            components = {"error": str(e)}
            if verbose:
                print(
                    f"  [ranker] Error on {candidate.get('candidate_id')}: {e}",
                    file=sys.stderr,
                )

        scored.append((score, candidate, components))

    if verbose:
        print(f"  [ranker] Scoring complete. Sorting top {top_n}...", file=sys.stderr)

    # Sort: score descending, candidate_id ascending on ties (spec requirement)
    # Note: candidate_id format is CAND_NNNNNNN — lexicographic == numeric for equal-length strings
    scored.sort(key=lambda x: (-x[0], x[1].get("candidate_id", "")))

    return scored[:top_n]
