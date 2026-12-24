# State machine

Source: [diagrams/state_machine.mmd](diagrams/state_machine.mmd) (hand-curated); rendered image: [diagrams/state_machine.png](diagrams/state_machine.png). `python scripts/export_diagram.py` writes the raw graph from the compiled LangGraph to `diagrams/state_machine.generated.mmd` so the two can be compared. Dotted edges are the shortcuts that skip the search pipeline.

```mermaid
flowchart LR
    START(("START<br/>user message")):::term

    subgraph TURN["One conversation turn - LangGraph run, state restored per thread_id (MemorySaver)"]
        direction LR
        PJ["<b>parse_jd</b><br/>classify intent<br/><i>search, refine, compare, explain,<br/>interview, detail, finalize, help</i>"]:::router
        ER["<b>extract_requirements</b><br/>parse JD or apply refinement<br/><i>must-have, nice-to-have, min years</i>"]:::prep

        subgraph ROUNDS["Multi-round screening"]
            direction TB
            SR["<b>search_resumes</b><br/><b>Round 1</b>: screen all 100 resumes<br/>skills + experience + RAG similarity<br/>keep top 10"]:::round
            RC["<b>rank_candidates</b><br/><b>Round 2</b>: deep analysis of the 10<br/><b>Round 3</b>: HIRE / NO-HIRE / borderline"]:::round
            SR --> RC
        end

        GR["<b>generate_report</b><br/>match table, strengths and gaps,<br/>ranking-change explanation"]:::report
        HF["<b>human_feedback</b><br/>compose reply from stored state<br/><i>compare, why-ranked, interview Qs,<br/>report, final recommendation, help</i>"]:::feedback
    end

    END(("END<br/>reply sent")):::term

    START --> PJ
    PJ -- "search / refine" --> ER
    PJ -. "follow-up questions<br/>(skip the search)" .-> HF
    ER -- "requirements found" --> SR
    ER -. "nothing understood<br/>(clarify)" .-> HF
    RC --> GR --> HF
    HF --> END
    END ~~~ NOTE["Next user message re-enters at START<br/>with state restored from the checkpoint"]:::note

    classDef note fill:#ffffff,stroke:#d9d9d9,color:#595959,stroke-dasharray: 3 3

    classDef term fill:#262626,stroke:#262626,color:#ffffff
    classDef router fill:#e6f4ff,stroke:#1677ff,color:#003a8c
    classDef prep fill:#e6fffb,stroke:#13c2c2,color:#00474f
    classDef round fill:#f6ffed,stroke:#52c41a,color:#135200
    classDef report fill:#f9f0ff,stroke:#722ed1,color:#391085
    classDef feedback fill:#fff0f6,stroke:#eb2f96,color:#780650
    style TURN fill:#fafafa,stroke:#bfbfbf,stroke-dasharray: 5 5
    style ROUNDS fill:#fcfff7,stroke:#95de64
```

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
