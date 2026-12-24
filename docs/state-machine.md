# State machine

<img src="diagrams/state_machine.png" alt="State machine" width="480">

Source: [diagrams/state_machine.mmd](diagrams/state_machine.mmd) (hand-curated Mermaid, rendered to [diagrams/state_machine.png](diagrams/state_machine.png) with `npx @mermaid-js/mermaid-cli -i state_machine.mmd -o state_machine.png -s 1 -b white`). `python scripts/export_diagram.py` writes the raw graph from the compiled LangGraph to `diagrams/state_machine.generated.mmd` so the two can be compared. Dotted edges are the shortcuts that skip the search pipeline.

Colour key: blue = intent routing, teal = requirement parsing, green = the three screening rounds, purple = report, pink = reply composition.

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
