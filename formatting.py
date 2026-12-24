"""Markdown rendering helpers for agent responses."""
from __future__ import annotations

from agent_tools.analysis import WEIGHTS

COMPONENT_LABELS = {
    "must": "Must-have coverage",
    "nice": "Nice-to-have coverage",
    "experience": "Experience",
    "similarity": "Semantic (RAG) similarity",
}


def pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def render_requirements(reqs: dict) -> str:
    must = ", ".join(reqs["must_have"]) or "none detected"
    nice = ", ".join(reqs["nice_to_have"]) or "none"
    years = f"{reqs['min_years']:g}+ years" if reqs["min_years"] else "not specified"
    return f"**Must-have:** {must}  \n**Nice-to-have:** {nice}  \n**Minimum experience:** {years}"


def render_report(reqs: dict, screened: int, shortlist: list[dict], changes: list[str],
                  rank_moves: list[str], top_n: int = 5) -> str:
    out = ["## Match report", "", render_requirements(reqs), ""]
    if changes:
        out += ["**Requirement changes:** " + "; ".join(changes), ""]
    out += [
        f"Round 1 screened {screened} resumes -> top {len(shortlist)} advanced to deep analysis (round 2); "
        "round 3 issued hire/no-hire recommendations.", "",
        "| Rank | Candidate | Title | Yrs | Score | Recommendation |", "|---|---|---|---|---|---|",
    ]
    for e in shortlist[:top_n]:
        rec = e["recommendation"] + (" (borderline)" if e["borderline"] else "")
        out.append(f"| {e['rank']} | {e['name']} | {e['title']} | {e['years']:g} | {pct(e['score'])} | {rec} |")
    if rank_moves:
        out += ["", "**Ranking changes:**", *[f"- {m}" for m in rank_moves]]
    if shortlist:
        out += ["", render_candidate(shortlist[0], heading=f"Top match: {shortlist[0]['name']}")]
    return "\n".join(out)


def render_candidate(e: dict, heading: str | None = None) -> str:
    rank = f"#{e['rank']}" if e.get("rank") else "unranked (outside the top-10 shortlist)"
    out = [f"### {heading or e['name']}", f"{e['title']} - {e['years']:g} years - rank {rank} - score {pct(e['score'])}"]
    rec = e["recommendation"] + (" (borderline)" if e["borderline"] else "")
    out.append(f"**Recommendation:** {rec}")
    out += ["**Strengths:**", *[f"- {s}" for s in e["strengths"] or ["none identified"]]]
    out += ["**Gaps:**", *[f"- {g}" for g in e["gaps"] or ["none identified"]]]
    if e["suggestions"]:
        out += ["**Improvement suggestions:**", *[f"- {s}" for s in e["suggestions"]]]
    out += ["**Score breakdown:** " + ", ".join(f"{COMPONENT_LABELS[k]} {pct(v)}" for k, v in e["components"].items())]
    return "\n".join(out)


def render_comparison(cmp: dict) -> str:
    cands = cmp["candidates"]
    header = "| | " + " | ".join(c["name"] for c in cands) + " |"
    rows = [header, "|---|" + "---|" * len(cands)]
    rows.append("| Title | " + " | ".join(c["title"] for c in cands) + " |")
    rows.append("| Experience | " + " | ".join(f"{c['years']:g} yrs" for c in cands) + " |")
    rows.append("| Score | " + " | ".join(pct(c["score"]) for c in cands) + " |")
    for skill, flags in cmp["matrix"].items():
        rows.append(f"| {skill} | " + " | ".join("yes" if f else "no" for f in flags) + " |")
    rows.append("| Recommendation | " + " | ".join(c["recommendation"] for c in cands) + " |")
    out = ["## Side-by-side comparison", "", *rows]
    if cmp["winner"]:
        out += ["", f"**Strongest overall:** {cmp['winner']}"]
    return "\n".join(out)


def render_explain_pair(a: dict, b: dict) -> str:
    hi, lo = (a, b) if a["score"] >= b["score"] else (b, a)
    out = [f"## Why {hi['name']} ranks above {lo['name']}", "",
           f"- {hi['name']}: {pct(hi['score'])} (rank {hi.get('rank') or 'unranked'})",
           f"- {lo['name']}: {pct(lo['score'])} (rank {lo.get('rank') or 'unranked'})", ""]
    if hi["score"] == lo["score"]:
        out.insert(1, "They are tied on score; ties are broken by years of experience.")
    diffs = []
    for key, label in COMPONENT_LABELS.items():
        if key in hi["components"] and key in lo["components"]:
            delta = (hi["components"][key] - lo["components"][key]) * WEIGHTS[key]
            diffs.append((abs(delta), f"- {label}: {pct(hi['components'][key])} vs {pct(lo['components'][key])}"))
    out += ["**Factor comparison (higher-ranked first):**", *[d for _, d in sorted(diffs, reverse=True)]]
    only_hi = [s for s in hi["matched_must"] if s not in lo["matched_must"]]
    only_lo = [s for s in lo["matched_must"] if s not in hi["matched_must"]]
    if only_hi:
        out.append(f"- Must-haves only {hi['name']} has: {', '.join(only_hi)}")
    if only_lo:
        out.append(f"- Must-haves only {lo['name']} has: {', '.join(only_lo)}")
    out.append(f"- Raw years of experience: {hi['years']:g} vs {lo['years']:g}")
    return "\n".join(out)


def render_interview(name: str, questions: list[str]) -> str:
    return f"## Screening questions for {name}\n\n" + "\n".join(f"{i}. {q}" for i, q in enumerate(questions, 1))


def render_final(shortlist: list[dict]) -> str:
    hires = [e for e in shortlist if e["recommendation"] == "HIRE"]
    border = [e for e in shortlist if e["borderline"]]
    out = ["## Final recommendation (round 3)", ""]
    if hires:
        out += ["**Hire:**", *[f"- {e['name']} ({pct(e['score'])})" for e in hires[:5]]]
    else:
        out.append("No candidate clears the hire bar for the current requirements.")
    if border:
        out += ["", "**Borderline (no-hire today, could close the gap):**"]
        for e in border[:3]:
            out.append(f"- {e['name']} ({pct(e['score'])}): " + "; ".join(e["suggestions"][:2] or ["see gaps"]))
    return "\n".join(out)


HELP = """I can screen the resume corpus for a role. Try:
- `Find me candidates with React and 3+ years experience` (or paste a full job description)
- `Compare the top 3 matches side by side`
- `Why did John rank higher than Jane?`
- `Also need Docker` / `Make TypeScript nice to have` / `At least 5 years` / `Drop React`
- `Show the report for Jane` / `Generate interview questions for John`
- `Give me the final recommendation`"""
