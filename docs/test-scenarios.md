# Test scenarios

Automated in [tests/test_conversations.py](../tests/test_conversations.py) (`python -m pytest -q`) and mirrored as demo flows in [demo.py](../demo.py).

| # | Scenario | Conversation | Verifies |
|---|---|---|---|
| 1 | Natural-language search + comparison | `Find me candidates with React and 3+ years experience` -> `Compare the top 3 matches side by side` | Requirement parsing, 100 -> 10 screening, comparison table uses the ranked candidates and scores |
| 2 | Job description | Multi-line JD with `Requirements:` and `Nice to have:` | Must vs nice split, minimum years, state stores the parsed requirements |
| 3 | Iterative refinement | `Python 3+ yrs` -> `Also need Docker and at least 6 years` -> `Make Docker nice to have and drop the experience bar to 4 years` | Add / demote / lower-bar edits, re-ranking, "Ranking changes" section, years change not mistaken for a removal |
| 4 | Explainability | `Why did John rank higher than Jane?` | Pairwise factor comparison; honest answer if the premise is wrong |
| 5 | Multi-round + final decision | Kubernetes/Terraform/Azure 5+ yrs -> `Give me the final recommendation` -> `How can the borderline candidates improve?` | Round 1/2 sizes, HIRE/NO-HIRE labels, borderline improvement suggestions |
| 6 | Interview questions + memory | `Generate interview questions for Jane` | Name resolution, tool call in trace, message history alternates user/assistant |
| 7 | Unclear input | `hello there` | Clarification response instead of an empty search |
| 8 | Tools | fs + RAG | Listing, reading, keyword search, path-traversal rejection, RAG ranking |
| 9 | HTTP | `/healthz`, `/chat` with `session_id`, `/` | Session continuity through the API |

CI runs the same suite (`_ci-python.yml`) on every pull request.

## Additional demo flows

`python demo.py` also runs these extra use cases (flow numbers 7-11; flows 1-6 mirror scenarios above). They are demonstrations, not pytest cases.

| Flow | Use case | Conversation |
|---|---|---|
| 7 | DevOps / cloud hiring | `AWS, Terraform and Docker, 5+ yrs` -> `Also need Kubernetes` -> `Give me the final recommendation` |
| 8 | Data engineering + comparison | `Python, SQL and AWS, 4+ yrs` -> compare top 3 -> report for the top candidate |
| 9 | Loosening requirements | strict 12+ yr search -> `Drop the experience bar to 3 years` -> `Make Java nice to have` |
| 10 | Named-candidate deep dive | report for John Smith -> interview questions -> why John ranked above Jane |
| 11 | Frontend + help | `React, TypeScript and CSS, 3+ yrs` -> improvement advice -> `help` |

## Application health check

`python demo.py --check-only` runs 8 PASS/FAIL checks (corpus, file tools, path-traversal guard, RAG, requirement extraction, graph compile, end-to-end turn, live HTTP `/healthz` + `/chat` + `/`) and exits 1 on any failure. Use `--no-health-check` to skip it.
