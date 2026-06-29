"""
reasoning.py — Generates specific, honest 1-2 sentence reasoning per candidate.

The output appears in the submission CSV's `reasoning` column and is read
by Stage-4 manual reviewers. Reasoning must:
  - Be specific to this candidate (name their actual skills, company, location)
  - Not hallucinate skills or achievements not in the profile
  - Flag genuine concerns (consulting-heavy career, long notice period, etc.)
  - Not be a generic template that could apply to any candidate
"""

from datetime import datetime
from src.config import TODAY, INDIA_PREFERRED_LOCATIONS


def _activity_string(last_active_date: str) -> tuple[int, str]:
    """Return (days_inactive, human-readable string)."""
    try:
        days = (TODAY - datetime.strptime(last_active_date, "%Y-%m-%d")).days
        if days <= 30:
            return days, "active in last 30 days"
        elif days <= 90:
            return days, f"last active {days}d ago"
        else:
            return days, f"inactive for {days}d"
    except (ValueError, TypeError):
        return 999, "activity unknown"


def _top_relevant_skills(candidate: dict, limit: int = 4) -> list[str]:
    """Return up to `limit` skill names that are relevant to the AI/ML role."""
    relevant_keywords = [
        "embedding", "vector", "pinecone", "qdrant", "faiss", "weaviate",
        "ranking", "retrieval", "nlp", "llm", "rag", "pytorch", "transformers",
        "python", "elasticsearch", "opensearch", "recommendation", "rerank",
        "bert", "gpt", "hugging", "semantic", "search", "fine-tun",
    ]
    results = []
    for s in candidate.get("skills", []):
        name = s.get("name", "")
        if any(kw in name.lower() for kw in relevant_keywords):
            results.append(name)
        if len(results) >= limit:
            break
    return results


def build_reasoning(candidate: dict, score: float, components: dict) -> str:
    """
    Build a 1-2 sentence reasoning string for a ranked candidate.
    Honeypot-flagged profiles get a short explanatory note instead.
    """
    if components.get("honeypot"):
        return "Profile flagged: impossible timeline or contradictory skill/experience signals."

    profile = candidate.get("profile", {})
    sig     = candidate.get("redrob_signals", {})

    title    = profile.get("current_title", "N/A")
    yoe      = profile.get("years_of_experience", 0)
    company  = profile.get("current_company", "N/A")
    location = profile.get("location", "N/A")
    country  = profile.get("country", "")

    key_skills   = _top_relevant_skills(candidate)
    notice       = sig.get("notice_period_days", 60)
    response_rate= sig.get("recruiter_response_rate", 0.5)
    open_to_work = sig.get("open_to_work_flag", False)
    days_inactive, activity_str = _activity_string(sig.get("last_active_date", ""))
    gh           = sig.get("github_activity_score", -1)

    # ── Sentence 1: technical / career profile ────────────────────────────────
    title_score  = components.get("title", 0)
    career_score = components.get("career", 0)
    skills_score = components.get("skills", 0)

    if title_score > 0.5 and career_score > 0.4:
        sent1 = f"{title} with {yoe:.1f}yr exp at {company}"
        if key_skills:
            sent1 += f"; strong in {', '.join(key_skills[:3])}"
        sent1 += "."
    elif skills_score > 0.4:
        skill_str = ", ".join(key_skills[:3]) if key_skills else "ML/AI stack"
        sent1 = f"{title} ({yoe:.1f}yr) with relevant skills: {skill_str}."
    else:
        sent1 = (
            f"{title} ({yoe:.1f}yr) — partial profile match; "
            "skills adjacent but not core fit."
        )

    # ── Sentence 2: availability + concerns ──────────────────────────────────
    positives = []
    concerns  = []

    # Positive signals
    if open_to_work:
        positives.append("open to work")
    loc_lower = location.lower()
    if any(l in loc_lower for l in INDIA_PREFERRED_LOCATIONS):
        positives.append(f"based in {location}")
    elif country.lower() == "india":
        positives.append("India-based")
    if gh != -1 and gh > 60:
        positives.append(f"strong GitHub activity ({gh:.0f}/100)")

    # Concerns
    if career_score < 0.3:
        concerns.append("career history lacks production ML evidence")
    if notice > 90:
        concerns.append(f"long notice period ({notice}d)")
    if response_rate < 0.3:
        concerns.append(f"low recruiter response rate ({response_rate:.0%})")
    if days_inactive > 180:
        concerns.append(f"inactive for {days_inactive}d")

    parts = []
    if positives:
        parts.append("; ".join(positives))
    if concerns:
        parts.append(f"concerns: {'; '.join(concerns)}")
    if not parts:
        parts.append(f"{activity_str}, response rate {response_rate:.0%}")

    sent2 = "; ".join(parts).capitalize() + "."
    return f"{sent1} {sent2}"
