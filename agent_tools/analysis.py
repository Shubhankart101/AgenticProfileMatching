"""Requirement extraction, candidate scoring, comparison and interview-question tools."""
from __future__ import annotations

import re
from pathlib import Path

from .fs_tools import load_candidate
from .skills import find_skills

NICE_MARKERS = re.compile(r"nice[- ]to[- ]have|preferred|bonus|good to have|optional|a plus|is a plus|desirable|ideally|preferably", re.I)
MUST_HEADING = re.compile(r"^\s*(requirements?|must[- ]have|required|qualifications|responsibilities|what you.ll)\b", re.I)
REMOVE_MARKERS = re.compile(r"\b(drop|remove|ignore|without|no longer|don't need|do not need|skip|exclude)\b", re.I)
YEARS = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", re.I)

WEIGHTS = {"must": 0.50, "nice": 0.15, "experience": 0.20, "similarity": 0.15}
HIRE_THRESHOLD = 0.75
BORDERLINE_THRESHOLD = 0.55


def _empty() -> dict:
    return {"title": "", "must_have": [], "nice_to_have": [], "min_years": None}


def extract_requirements(jd: str) -> dict:
    """Parse a job description / query into must-have vs nice-to-have skills and minimum years."""
    reqs = _empty()
    lines = [ln.strip() for ln in re.split(r"[\n]+", jd) if ln.strip()]
    reqs["title"] = lines[0][:80] if lines else ""
    nice_mode = False
    for line in lines:
        if NICE_MARKERS.search(line):
            nice_mode = True
        elif MUST_HEADING.match(line):
            nice_mode = False
        target = "nice_to_have" if nice_mode else "must_have"
        for skill in find_skills(line):
            if skill not in reqs["must_have"] and skill not in reqs["nice_to_have"]:
                reqs[target].append(skill)
        if reqs["min_years"] is None and not nice_mode:
            years = YEARS.search(line)
            if years:
                reqs["min_years"] = float(years.group(1))
    return reqs


def apply_refinement(reqs: dict, message: str) -> tuple[dict, list[str]]:
    """Adjust requirements mid-conversation. Returns (new requirements, human-readable changes)."""
    new = {**reqs, "must_have": list(reqs["must_have"]), "nice_to_have": list(reqs["nice_to_have"])}
    changes: list[str] = []
    clauses = re.split(r"[.;,\n]| but | and (?=drop|remove|ignore|no longer|also|make)", message, flags=re.I)
    for clause in clauses:
        skills = find_skills(clause)
        years = YEARS.search(clause)
        if years and float(years.group(1)) != new["min_years"]:
            new["min_years"] = float(years.group(1))
            changes.append(f"minimum experience set to {new['min_years']:g}+ years")
        if REMOVE_MARKERS.search(clause):
            for s in skills:
                if s in new["must_have"] or s in new["nice_to_have"]:
                    new["must_have"] = [x for x in new["must_have"] if x != s]
                    new["nice_to_have"] = [x for x in new["nice_to_have"] if x != s]
                    changes.append(f"removed requirement '{s}'")
            continue
        wants_nice = bool(NICE_MARKERS.search(clause)) or "nice" in clause.lower()
        for s in skills:
            if wants_nice and s not in new["nice_to_have"]:
                if s in new["must_have"]:
                    new["must_have"].remove(s)
                new["nice_to_have"].append(s)
                changes.append(f"'{s}' is now nice-to-have")
            elif not wants_nice and s not in new["must_have"]:
                if s in new["nice_to_have"]:
                    new["nice_to_have"].remove(s)
                new["must_have"].append(s)
                changes.append(f"'{s}' is now a must-have")
    return new, changes


def _credit(cand: dict, skill: str) -> float:
    listed, used = skill in cand["skills"], skill in cand["history_skills"]
    return 1.0 if listed and used else 0.75 if listed else 0.5 if used else 0.0


def evaluate_candidate(cand: dict, reqs: dict, similarity: float = 0.0) -> dict:
    """Score one candidate against the requirements and explain the result."""
    must, nice = reqs["must_have"], reqs["nice_to_have"]
    must_cov = sum(_credit(cand, s) for s in must) / len(must) if must else None
    nice_cov = sum(_credit(cand, s) for s in nice) / len(nice) if nice else None
    target = reqs["min_years"] or 8.0
    exp_score = min(cand["years"] / target, 1.0)

    components = {"must": must_cov, "nice": nice_cov, "experience": exp_score, "similarity": min(similarity, 1.0)}
    active = {k: v for k, v in components.items() if v is not None}
    total_weight = sum(WEIGHTS[k] for k in active)
    score = sum(WEIGHTS[k] * v for k, v in active.items()) / total_weight

    missing = [s for s in must if _credit(cand, s) == 0]
    exp_ok = reqs["min_years"] is None or cand["years"] >= reqs["min_years"]
    hire = score >= HIRE_THRESHOLD and not missing and exp_ok
    borderline = not hire and score >= BORDERLINE_THRESHOLD

    strengths = [f"{s}: listed and used in work history" for s in must if _credit(cand, s) == 1.0]
    strengths += [f"{s}: listed in skills" for s in must if _credit(cand, s) == 0.75]
    strengths += [f"Nice-to-have {s}" for s in nice if _credit(cand, s) > 0]
    if reqs["min_years"] and cand["years"] >= reqs["min_years"]:
        strengths.append(f"{cand['years']:g} years experience (needs {reqs['min_years']:g}+)")
    gaps = [f"Missing must-have: {s}" for s in missing]
    gaps += [f"{s} only weakly evidenced" for s in must if 0 < _credit(cand, s) <= 0.5]
    gaps += [f"Missing nice-to-have: {s}" for s in nice if _credit(cand, s) == 0]
    if not exp_ok:
        gaps.append(f"Experience shortfall: {cand['years']:g} vs {reqs['min_years']:g}+ years")

    suggestions = []
    if borderline or not hire:
        suggestions += [f"Build hands-on {s} experience (project work or certification)" for s in missing]
        if not exp_ok:
            suggestions.append(f"Gain ~{reqs['min_years'] - cand['years']:g} more year(s) of relevant experience")
        suggestions += [f"Show {s} in recent work history, not only the skills list" for s in must if _credit(cand, s) == 0.75]

    return {
        "id": cand["id"], "name": cand["name"], "title": cand["title"], "years": cand["years"],
        "score": round(score, 4),
        "components": {k: round(v, 3) for k, v in active.items()},
        "matched_must": [s for s in must if s not in missing],
        "missing_must": missing,
        "matched_nice": [s for s in nice if _credit(cand, s) > 0],
        "strengths": strengths, "gaps": gaps, "suggestions": suggestions,
        "recommendation": "HIRE" if hire else "NO-HIRE", "borderline": borderline,
    }


def compare_candidates(candidate_ids: list[str], requirements: dict | None = None,
                       resume_dir: str | Path | None = None, evaluations: dict[str, dict] | None = None) -> dict:
    """Head-to-head comparison of candidates; skill matrix covers requirement skills (or own skills).

    `evaluations` lets callers reuse scores already computed in the ranking so numbers stay consistent.
    """
    cands = [load_candidate(cid, resume_dir) for cid in candidate_ids]
    reqs = requirements or _empty()
    skills = reqs["must_have"] + reqs["nice_to_have"] or sorted({s for c in cands for s in c["skills"]})
    evals = [(evaluations or {}).get(c["id"]) or evaluate_candidate(c, reqs) for c in cands]
    matrix = {s: [_credit(c, s) > 0 for c in cands] for s in skills}
    best = max(evals, key=lambda e: e["score"]) if requirements else None
    return {"candidates": evals, "skills": skills, "matrix": matrix, "winner": best["name"] if best else None}


def generate_interview_questions(candidate_id: str, requirements: dict | None = None,
                                 resume_dir: str | Path | None = None) -> list[str]:
    """Screening questions: depth on strengths, probes on gaps, plus behavioural questions."""
    cand = load_candidate(candidate_id, resume_dir)
    reqs = requirements or _empty()
    questions: list[str] = []
    focus = [s for s in reqs["must_have"] if _credit(cand, s) > 0] or cand["skills"][:3]
    for s in focus[:3]:
        questions.append(f"Walk me through the most complex {s} problem you solved. What trade-offs did you make?")
    for s in reqs["must_have"]:
        if _credit(cand, s) == 0:
            questions.append(f"The role needs {s} and your resume doesn't show it. How quickly could you ramp up, and on what evidence?")
        elif _credit(cand, s) == 0.5:
            questions.append(f"{s} appears in your work history but not your skills list. How deep is your hands-on {s} experience?")
    if reqs["min_years"] and cand["years"] < reqs["min_years"]:
        questions.append(f"The role prefers {reqs['min_years']:g}+ years; how have you shown senior-level ownership with {cand['years']:g}?")
    questions += [
        "Describe a time you disagreed with a teammate on a technical decision. How was it resolved?",
        "Tell me about a project that failed or slipped. What did you change afterwards?",
    ]
    return questions
