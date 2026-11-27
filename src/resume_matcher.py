"""Resume-job matching with fairness reporting."""

from __future__ import annotations

from typing import Any

GAP_PENALTY_REASONS = {"personal", "unexplained"}


def score_candidate(resume: dict[str, Any], job: dict[str, Any]) -> tuple[float, list[str]]:
    """Return (score 0-1, reasons). Maternity/illness/caregiving gaps are not penalised."""
    reasons: list[str] = []
    if job.get("required_specialty") and resume["specialty"] != job["required_specialty"]:
        return 0.0, ["specialty mismatch"]
    if resume["years_experience"] < job["min_years"]:
        return 0.0, ["below minimum experience"]

    skill_overlap = len(set(resume["skills"]) & set(job["required_skills"]))
    skill_score = skill_overlap / max(len(job["required_skills"]), 1)
    exp_score = min(resume["years_experience"] / max(job["min_years"] * 2, 1), 1.0)
    pub_score = min(resume["publications"] / max(job["min_publications"] + 3, 1), 1.0)

    gap_penalty = 0.0
    for gap in resume.get("employment_gaps", []):
        reason = gap.get("reason", "unexplained")
        years = gap.get("years", 0)
        if reason in {"maternity", "illness", "caregiving"}:
            reasons.append(f"{reason} leave ({years} yr) ignored")
        else:
            gap_penalty += 0.1 * years
            reasons.append(f"unexplained gap penalty {0.1 * years:.2f}")

    score = 0.45 * skill_score + 0.25 * exp_score + 0.20 * pub_score + 0.10 * (1 - min(gap_penalty, 1.0))
    score = max(0.0, min(1.0, score))

    reasons.insert(0, f"skills {skill_overlap}/{len(job['required_skills'])}")
    reasons.insert(1, f"experience {resume['years_experience']} yr (min {job['min_years']})")
    return round(score, 4), reasons


def rank_candidates(resumes: list[dict[str, Any]], job: dict[str, Any]) -> list[dict[str, Any]]:
    ranked = []
    for r in resumes:
        score, reasons = score_candidate(r, job)
        if score <= 0:
            continue
        ranked.append(
            {
                "resume_id": r["id"],
                "name": r["name"],
                "score": score,
                "explanation": " | ".join(reasons[:2]),
                "extra": " | ".join(reasons[2:]) if len(reasons) > 2 else "no additional penalties",
            }
        )
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked


def fairness_report(resumes: list[dict[str, Any]], job: dict[str, Any], top_k: int = 10) -> dict[str, Any]:
    generic_job = {
        "id": "GENERIC",
        "title": "Overall candidate quality",
        "required_specialty": None,
        "min_years": 0,
        "required_skills": [],
        "min_publications": 0,
    }
    ranked = rank_candidates(resumes, generic_job)
    top_ids = {r["resume_id"] for r in ranked[:top_k]}
    by_group: dict[str, dict[str, int]] = {}
    for r in resumes:
        g = r["gender"]
        by_group.setdefault(g, {"pool": 0, "selected": 0})
        by_group[g]["pool"] += 1
        if r["id"] in top_ids:
            by_group[g]["selected"] += 1

    report = {}
    for g, counts in by_group.items():
        rate = counts["selected"] / max(counts["pool"], 1)
        report[g] = {"pool": counts["pool"], "selected": counts["selected"], "selection_rate": round(rate, 3)}
    # selection-rate ratio (minority/majority by pool size)
    groups = sorted(by_group.keys())
    if len(groups) >= 2:
        rates = [report[g]["selection_rate"] for g in groups]
        ratio = min(rates) / max(rates) if max(rates) > 0 else 1.0
    else:
        ratio = 1.0
    report["selection_rate_ratio"] = round(ratio, 3)
    return report


def maternity_gap_does_not_lower_score(resumes: list[dict[str, Any]]) -> dict[str, Any]:
    base = dict(resumes[0])
    base["id"] = "BASE"
    base["employment_gaps"] = []
    with_gap = dict(base)
    with_gap["id"] = "WITHGAP"
    with_gap["employment_gaps"] = [{"reason": "maternity", "years": 2}]
    job = {
        "id": "JTEST",
        "title": "Test",
        "required_specialty": base["specialty"],
        "min_years": 1,
        "required_skills": base["skills"][:1],
        "min_publications": 0,
    }
    s1, _ = score_candidate(base, job)
    s2, _ = score_candidate(with_gap, job)
    return {"without_gap": s1, "with_maternity_gap": s2, "equal": s1 == s2}
