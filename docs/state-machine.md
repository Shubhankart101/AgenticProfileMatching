# State machine

Generated from the compiled graph by `python scripts/export_diagram.py` (source: [diagrams/state_machine.mmd](diagrams/state_machine.mmd)). Dotted edges are conditional.

```mermaid
graph TD;
	__start__([__start__]):::first
	parse_jd(parse_jd)
	extract_requirements(extract_requirements)
	search_resumes(search_resumes)
	rank_candidates(rank_candidates)
	generate_report(generate_report)
	human_feedback(human_feedback)
	__end__([__end__]):::last
	__start__ --> parse_jd;
	parse_jd -.->|search / refine| extract_requirements;
	parse_jd -.->|compare / explain / interview / detail / finalize / help| human_feedback;
	extract_requirements -.->|requirements found| search_resumes;
	extract_requirements -.->|nothing understood: clarify| human_feedback;
	search_resumes --> rank_candidates;
	rank_candidates --> generate_report;
	generate_report --> human_feedback;
	human_feedback --> __end__;
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

## Node reference

| Node | Reads | Writes | Notes |
|---|---|---|---|
| `parse_jd` | latest message | `intent`, `jd_text`, `reasoning` | Rule-based intent classifier (`search`, `refine`, `compare`, `explain`, `interview`, `detail`, `finalize`, `help`). First message is always a search. |
| `extract_requirements` | `jd_text` or refinement message | `requirements`, `req_changes`, `prev_ranks` | New search -> parse JD; refine -> `apply_refinement` on existing requirements and remember previous ranks. |
| `search_resumes` | `requirements` | `screen`, `screened_count` | **Round 1**: screen all resumes (skills listed + experience + RAG similarity) -> top 10. |
| `rank_candidates` | `screen` | `shortlist` | **Round 2**: deep analysis of the 10 (skill evidence in work history, experience, similarity). **Round 3**: hire / no-hire / borderline. |
| `generate_report` | `shortlist`, `prev_ranks` | `report` | Match table, strengths/gaps of top match, ranking-change explanation. |
| `human_feedback` | everything | `response`, `messages` | Composes the reply. Answers follow-ups from stored state; the conversation continues on the next turn (the feedback loop is carried by the checkpointer thread). |

## Why the loop is turn-based

`human_feedback -> END` finishes one turn; the next user message re-enters at `START` with state restored from the checkpoint. A refinement therefore re-runs `extract_requirements -> ... -> human_feedback`, while a question skips straight to `human_feedback`. This keeps every turn a complete, inspectable graph run (see the `[agent reasoning]` trace in `demo.py`).
