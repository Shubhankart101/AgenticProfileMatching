# Agent design

## State (`AgentState`)

| Field | Purpose |
|---|---|
| `messages` | Conversation history (user + assistant), appended with a reducer. |
| `jd_text`, `requirements` | Job requirements understanding: `must_have`, `nice_to_have`, `min_years`, `title`. |
| `req_changes`, `prev_ranks` | What a refinement changed and where everyone ranked before - powers "explain changes in rankings". |
| `screen` | Round-1 result (top 10 of the corpus). |
| `shortlist` | Rounds 2-3 result: each candidate's score, component breakdown, strengths, gaps, suggestions, recommendation. |
| `report`, `response`, `reasoning` | Rendered report, final reply, per-turn decision trace. |

## Tools

| Tool | Module | Description |
|---|---|---|
| `list_directory`, `read_file`, `search_files`, `get_file_info` | `fs_tools` | File-system tools restricted to the resume directory. |
| `rag_search(query, k)` | `rag` | TF-IDF cosine retrieval, returns id, name, score, snippet. |
| `extract_requirements(jd)` | `analysis` | Splits skills into must-have vs nice-to-have using markers (`Nice to have:`, `preferred`, `bonus`, `plus`...) and pulls `N+ years`. |
| `compare_candidates(ids)` | `analysis` | Head-to-head table: title, years, score, per-skill matrix, recommendation. |
| `generate_interview_questions(id)` | `analysis` | Depth questions on strengths, probes on gaps/weak evidence, behavioural questions. |
| `apply_refinement(reqs, message)` | `analysis` | Add / remove / demote-to-nice requirements and change minimum years. |

## Scoring

Skill credit for each required skill: **1.0** listed in *Skills* and used in *Work History*, **0.75** listed only, **0.5** in work history only, **0** absent.

| Component | Weight | Definition |
|---|---|---|
| Must-have coverage | 0.50 | Mean credit over must-have skills |
| Nice-to-have coverage | 0.15 | Mean credit over nice-to-have skills |
| Experience | 0.20 | `min(years / min_years, 1)` (target 8 years when none requested) |
| RAG similarity | 0.15 | TF-IDF similarity normalised to the best match in the corpus |

Components that don't apply (e.g. no nice-to-haves) are dropped and weights renormalised.

### Multi-round screening

1. **Round 1 - screen:** all resumes (100) scored from the skills list, experience and similarity -> top 10.
2. **Round 2 - deep analysis:** the 10 are re-scored with work-history evidence; ranked by score, ties by years.
3. **Round 3 - recommendation:** `HIRE` if score >= 0.75, no missing must-have and minimum experience met. Otherwise `NO-HIRE`, flagged **borderline** if score >= 0.55.

## Explainability

- **Match report** per candidate: strengths, gaps, score breakdown, recommendation.
- **Pairwise explanation** (`Why did John rank higher than Jane?`): factor-by-factor comparison ordered by weighted impact, must-haves only one has, raw years. If the user's premise is wrong, the answer states the actual order.
- **Improvement suggestions** for no-hire candidates: missing skills to build, years to gain, skills evidenced only in the skills list.
- **Ranking-change explanation** after every refinement: requirement changes plus rank moves (`Rohan: #9 -> #8`, entered/dropped the shortlist).

## Resume format

```text
Name / Title / Experience: N years / Location / Education / Skills: a, b, c / Summary: ...
Work History:
- Title, Company (2021-2024): delivered production features using A, B
```

Any `.txt` file in that shape dropped into `data/resumes/` (or `RESUME_DIR`) is picked up.
