"""
scorers.py — Six independent scoring functions, one per signal component.

Each function takes a candidate dict and returns a float in [0.0, 1.0].
They are combined in ranker.py using the weights defined in config.py.

Components:
  score_title()      — Role/title alignment (anti-keyword-stuffer filter)
  score_skills()     — Core technical skills match with quality weighting
  score_career()     — Career narrative: deployed systems at product companies
  score_experience() — Years of experience fit + hands-on code evidence
  score_education()  — CS/ML field relevance + institution tier
  score_behavioral() — Availability, activity, responsiveness, location fit
"""

from datetime import datetime
from src.config import (
    TODAY,
    GOOD_TITLES, BAD_TITLES,
    CORE_SKILLS, MUST_HAVE_SKILLS, MUST_HAVE_WEIGHTS, WRONG_DOMAIN_SKILLS,
    CONSULTING_COMPANIES, DEPLOYMENT_KEYWORDS, ML_KEYWORDS, HANDS_ON_KEYWORDS,
    RELEVANT_FIELDS, TIER_SCORES, POSTGRAD_DEGREES, UNDERGRAD_DEGREES,
    INDIA_PREFERRED_LOCATIONS, BEHAVIORAL_WEIGHTS,
)


# 1. Title / Role Alignment  (weight: 0.25)

def score_title(candidate: dict) -> float:
    """
    Primary anti-keyword-stuffer filter.
    Checks current title and the 3 most recent career titles.
    Hard near-zero for fundamentally wrong domains (HR, content, etc.).
    Bonus for seniority signals in ML roles.
    """
    current_title = candidate.get("profile", {}).get("current_title", "").lower()

    # Hard near-zero for wrong domain — skills list can't save them
    for bad in BAD_TITLES:
        if bad in current_title:
            return 0.05

    score = 0.0

    # Current title match
    for good in GOOD_TITLES:
        if good in current_title:
            score += 0.7
            break

    # Bonus for exact strong matches
    if "ai engineer" in current_title or "ml engineer" in current_title:
        score = min(score + 0.2, 1.0)

    # Check 3 most recent career titles
    recent_titles = [
        j.get("title", "").lower()
        for j in sorted(
            candidate.get("career_history", []),
            key=lambda x: x.get("start_date", ""),
            reverse=True,
        )
    ][:3]

    for title in recent_titles:
        for good in GOOD_TITLES:
            if good in title:
                score = max(score, 0.5)
                break
        if any(s in title for s in ("senior", "lead", "staff", "principal")):
            score = min(score + 0.1, 1.0)

    return min(score, 1.0)

# 2. Core Skills Match  (weight: 0.25)

def score_skills(candidate: dict) -> float:
    """
    Scores technical skills for this specific role.
    Combines breadth (how many core skills are present) with
    specificity (are the must-have sub-signals covered?).
    Weights each skill by proficiency level and usage duration.
    Penalizes profiles where wrong-domain skills dominate.
    """
    skills = candidate.get("skills", [])
    if not skills:
        return 0.1

    skill_data = {s.get("name", "").lower(): s for s in skills}
    skill_names = set(skill_data.keys())

    # ── Breadth score: weighted core skill matches ────────────────────────────
    core_matches = []
    for skill_name, skill in skill_data.items():
        for core in CORE_SKILLS:
            if core in skill_name or skill_name in core:
                proficiency_weight = {
                    "expert": 1.0, "advanced": 0.8,
                    "intermediate": 0.5, "beginner": 0.2,
                }.get(skill.get("proficiency", "beginner"), 0.2)
                duration   = min(skill.get("duration_months", 0) / 36.0, 1.0)
                endorsements = min(skill.get("endorsements", 0) / 50.0, 1.0)
                match_score = proficiency_weight * (0.6 + 0.2 * duration + 0.2 * endorsements)
                core_matches.append(match_score)
                break

    breadth = sum(sorted(core_matches, reverse=True)[:10]) / 10.0 if core_matches else 0.0

    # ── Specificity score: must-have sub-signals ──────────────────────────────
    specificity = sum(
        weight
        for signal, weight in MUST_HAVE_WEIGHTS.items()
        if any(kw in name for name in skill_names for kw in MUST_HAVE_SKILLS[signal])
    )

    # ── Wrong-domain penalty ──────────────────────────────────────────────────
    wrong_count = sum(
        1 for name in skill_names
        if any(w in name for w in WRONG_DOMAIN_SKILLS)
    )
    wrong_ratio = wrong_count / max(len(skills), 1)
    domain_penalty = 0.4 if wrong_ratio > 0.5 else 1.0

    return min((0.4 * breadth + 0.6 * specificity) * domain_penalty, 1.0)


# 3. Career Narrative  (weight: 0.20)

def score_career(candidate: dict) -> float:
    """
    Evaluates whether the candidate has shipped ML systems in production
    at product companies (not just consulting/services).
    Scans job descriptions for deployment evidence and ML-relevant keywords.
    Applies a consulting penalty for careers spent entirely at services firms.
    """
    career = candidate.get("career_history", [])
    if not career:
        return 0.1

    total_months = sum(j.get("duration_months", 0) for j in career)
    if total_months == 0:
        return 0.1

    consulting_months = 0
    product_ml_months = 0
    deployment_evidence = 0.0
    ml_relevance_score = 0.0

    for job in career:
        company    = job.get("company", "").lower()
        desc       = job.get("description", "").lower()
        duration   = job.get("duration_months", 0)

        is_consulting = any(c in company for c in CONSULTING_COMPANIES)

        if is_consulting:
            consulting_months += duration
        else:
            dep_count = sum(1 for kw in DEPLOYMENT_KEYWORDS if kw in desc)
            ml_count  = sum(1 for kw in ML_KEYWORDS if kw in desc)

            if ml_count >= 3 and dep_count >= 1:
                product_ml_months += duration
                deployment_evidence += min(ml_count / 10.0, 1.0)

            ml_relevance_score += ml_count * duration

    consulting_penalty = 1.0 - 0.7 * (consulting_months / total_months)
    product_ml_ratio   = product_ml_months / total_months
    ml_norm            = min(ml_relevance_score / (total_months * 5), 1.0)
    deploy_norm        = min(deployment_evidence / max(len(career), 1), 1.0)

    raw = 0.35 * product_ml_ratio + 0.35 * ml_norm + 0.30 * deploy_norm
    return min(raw * consulting_penalty, 1.0)


# 4. Experience Fit  (weight: 0.10)

def score_experience(candidate: dict) -> float:
    """
    Scores years of experience against the JD's ideal range (5-9 years).
    Applies an additional penalty if the current role shows no evidence
    of hands-on coding (architecture-only roles don't fit a founding eng. JD).
    """
    yoe = candidate.get("profile", {}).get("years_of_experience", 0)

    if 5 <= yoe <= 9:
        base = 1.0
    elif yoe < 5:
        base = max(0.3, yoe / 5.0)
    else:
        base = max(0.7, 1.0 - (yoe - 9) * 0.03)

    # Hands-on code check in current role
    current = next(
        (j for j in candidate.get("career_history", []) if j.get("is_current")),
        None,
    )
    if current:
        desc = current.get("description", "").lower()
        if not any(kw in desc for kw in HANDS_ON_KEYWORDS):
            base *= 0.7  # Penalize pure architecture roles

    return min(base, 1.0)


# 5. Education Signal  (weight: 0.05)

def score_education(candidate: dict) -> float:
    """
    Scores the best education entry for field relevance and institution tier.
    Returns a neutral 0.3 when no education data is present.
    """
    edu = candidate.get("education", [])
    if not edu:
        return 0.3

    best = 0.0
    for e in edu:
        tier        = e.get("tier", "tier_4")
        field       = e.get("field_of_study", "").lower()
        degree      = e.get("degree", "").lower()

        tier_score   = TIER_SCORES.get(tier, 0.4)
        field_score  = 1.0 if any(f in field for f in RELEVANT_FIELDS) else 0.3
        degree_score = (
            1.0 if any(d in degree for d in POSTGRAD_DEGREES)
            else 0.8 if any(d in degree for d in UNDERGRAD_DEGREES)
            else 0.5
        )

        entry_score = 0.4 * tier_score + 0.4 * field_score + 0.2 * degree_score
        best = max(best, entry_score)

    return min(best, 1.0)


# 6. Behavioral Availability  (weight: 0.15)

def score_behavioral(candidate: dict) -> float:
    """
    Scores behavioral and availability signals from redrob_signals.
    A technically strong candidate who is inactive, unresponsive, or
    outside India with no relocation intent scores low here.

    Sub-signals (weights defined in config.BEHAVIORAL_WEIGHTS):
      activity        — recency of last platform activity
      open_to_work    — explicit flag
      response_rate   — fraction of recruiter messages answered
      location        — India + preferred cities vs. elsewhere
      notice_period   — days until available (shorter = better)
      github          — platform activity score (technical engagement proxy)
      interview_cr    — interview completion rate (reliability signal)
      completeness    — profile completeness score
    """
    sig     = candidate.get("redrob_signals", {})
    profile = candidate.get("profile", {})

    # Activity recency
    try:
        days_inactive = (
            TODAY - datetime.strptime(sig.get("last_active_date", "2020-01-01"), "%Y-%m-%d")
        ).days
        if   days_inactive <= 30:  activity = 1.0
        elif days_inactive <= 90:  activity = 0.7
        elif days_inactive <= 180: activity = 0.4
        elif days_inactive <= 365: activity = 0.2
        else:                      activity = 0.05
    except (ValueError, TypeError):
        activity = 0.3

    # Open to work
    open_to_work = 1.0 if sig.get("open_to_work_flag", False) else 0.3

    # Response rate (direct pass-through)
    response_rate = sig.get("recruiter_response_rate", 0.5)

    # Location fit
    location = profile.get("location", "").lower()
    country  = profile.get("country", "").lower()
    relocate = sig.get("willing_to_relocate", False)

    if any(loc in location for loc in INDIA_PREFERRED_LOCATIONS):
        location_score = 1.0
    elif country == "india":
        location_score = 0.8 if relocate else 0.6
    elif relocate:
        location_score = 0.5
    else:
        location_score = 0.2

    # Notice period
    notice = sig.get("notice_period_days", 60)
    if   notice <= 30:  notice_score = 1.0
    elif notice <= 60:  notice_score = 0.8
    elif notice <= 90:  notice_score = 0.5
    else:               notice_score = 0.3

    # GitHub activity (-1 = no GitHub linked → neutral 0.3)
    gh = sig.get("github_activity_score", -1)
    github_score = 0.3 if gh == -1 else gh / 100.0

    # Interview completion rate
    icr = sig.get("interview_completion_rate", 0.7)

    # Profile completeness
    completeness = sig.get("profile_completeness_score", 50) / 100.0

    sub_scores = {
        "activity":      activity,
        "open_to_work":  open_to_work,
        "response_rate": response_rate,
        "location":      location_score,
        "notice_period": notice_score,
        "github":        github_score,
        "interview_cr":  icr,
        "completeness":  completeness,
    }

    score = sum(BEHAVIORAL_WEIGHTS[k] * v for k, v in sub_scores.items())
    return min(score, 1.0)
