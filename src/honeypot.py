"""
honeypot.py — Detects synthetically impossible or fraudulent candidate profiles.

The dataset contains ~80 honeypot profiles with subtly impossible signals.
Including >10% in the top-100 submission triggers disqualification.

Detection rules (any one is sufficient to flag):
  1. Impossible timeline  — start_date after end_date, or stated duration
                            differs from actual by more than MAX_DURATION_DISCREPANCY_MONTHS
  2. Skill inflation      — ≥ MIN_EXPERT_ZERO_DURATION_COUNT "expert" skills
                            with 0 months of usage
  3. Experience gap       — total career months < YoE * 12 * MIN_CAREER_MONTHS_RATIO
                            (major discrepancy between stated and actual career length)
"""

from datetime import datetime
from src.config import (
    MAX_DURATION_DISCREPANCY_MONTHS,
    MIN_EXPERT_ZERO_DURATION_COUNT,
    MIN_CAREER_MONTHS_RATIO,
    HONEYPOT_SCORE,
)


def _check_timeline(career: list) -> bool:
    """Return True if any job has an impossible or severely inconsistent timeline."""
    for job in career:
        try:
            start = datetime.strptime(job["start_date"], "%Y-%m-%d")
            end_raw = job.get("end_date")
            if end_raw:
                end = datetime.strptime(end_raw, "%Y-%m-%d")
                if start > end:
                    return True  # Started after it ended
                stated = job.get("duration_months", 0)
                actual = (end.year - start.year) * 12 + (end.month - start.month)
                if stated > 0 and abs(stated - actual) > MAX_DURATION_DISCREPANCY_MONTHS:
                    return True
        except (ValueError, TypeError, KeyError):
            pass
    return False


def _check_skill_inflation(skills: list) -> bool:
    """Return True if too many 'expert' skills have 0 months of usage."""
    expert_zero = sum(
        1 for s in skills
        if s.get("proficiency") == "expert" and s.get("duration_months", 1) == 0
    )
    return expert_zero >= MIN_EXPERT_ZERO_DURATION_COUNT


def _check_experience_gap(career: list, stated_yoe: float) -> bool:
    """Return True if total career months is far below stated years of experience."""
    if stated_yoe <= 3:
        return False  # Too little YoE to reliably flag
    total_months = sum(j.get("duration_months", 0) for j in career)
    return total_months < stated_yoe * 12 * MIN_CAREER_MONTHS_RATIO


def is_honeypot(candidate: dict) -> bool:
    """
    Return True if the candidate profile contains impossible or fraudulent signals.
    Honeypot profiles are assigned HONEYPOT_SCORE and will not appear in the top 100.
    """
    career = candidate.get("career_history", [])
    skills = candidate.get("skills", [])
    stated_yoe = candidate.get("profile", {}).get("years_of_experience", 0)

    return (
        _check_timeline(career)
        or _check_skill_inflation(skills)
        or _check_experience_gap(career, stated_yoe)
    )
