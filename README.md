# Agentic Profile Matching

A conversational **LangGraph** agent that screens a corpus of resumes against a job description, ranks candidates, explains its reasoning, and supports iterative refinement - plus modular **Azure Terraform** infrastructure and reusable **CI/CD pipeline templates** to host it on Azure Container Apps.

The agent is fully deterministic (keyword/skill extraction + a dependency-free TF-IDF retriever), so it runs offline with no API keys.

## Quick start

```powershell
pip install -r requirements.txt -r requirements-dev.txt
python demo.py              # health check + scripted demo: 11 conversation flows with the reasoning trace
python demo.py --flow 9     # run a single flow (1-11)
python demo.py --verbose    # full replies + reasoning trace (default output is compact)
python demo.py --check-only # just the application health check (8 checks incl. a live HTTP server; exit code 1 on failure)
python chat_cli.py --trace  # interactive chat
python -m pytest -q         # conversation-flow + API tests
uvicorn api:app --reload    # web chat on http://localhost:8000
```

### Streamlit and Gradio interfaces

Install the optional UI dependencies:

```powershell
pip install -r requirements-ui.txt
```

Launch the API and selected UI together with `demo.py`:

```powershell
python demo.py --ui streamlit
# Or:
python demo.py --ui gradio
```

Open the UI URL printed by Streamlit or Gradio. `demo.py` starts a local API on
a free port and configures the frontend to use it; press Ctrl+C to stop both.
Both UIs show the agent's reasoning trace with each reply. Alternatively, start
the API and frontend separately if you want to configure the API host yourself
using `AGENT_API_URL`.

`demo.py` generates 100 synthetic resumes into `data/resumes/` if they are missing (they are also committed; regenerate with `python generate_resumes.py`).

## Try it

```text
you> Find me candidates with React and 3+ years experience
you> Compare the top 3 matches side by side
you> Why did John rank higher than Jane?
you> Also need Docker and at least 6 years        # refinement -> re-rank + explained changes
you> Give me the final recommendation             # round-3 hire / no-hire
```

## How it maps to the assignment

| Requirement | Where |
|---|---|
| **A1** Agent state (history, job requirements, shortlist + reasoning) | `AgentState` in [matching_agent.py](matching_agent.py) |
| **A1** Graph: START -> Parse JD -> Extract Requirements -> Search Resumes -> Rank -> Report -> Human Feedback -> END | `build_graph()` in [matching_agent.py](matching_agent.py), [state machine](docs/state-machine.md) |
| **A2** File-system tools | [agent_tools/fs_tools.py](agent_tools/fs_tools.py) |
| **A2** RAG search tool | [agent_tools/rag.py](agent_tools/rag.py) |
| **A2** `extract_requirements`, `compare_candidates`, `generate_interview_questions` | [agent_tools/analysis.py](agent_tools/analysis.py) |
| **B** Conversational interface + iterative refinement | `classify_intent`, `apply_refinement`, [chat_cli.py](chat_cli.py), [api.py](api.py) |
| **C** Multi-round screening (100 -> 10 -> hire/no-hire) | `search_resumes`, `rank_candidates` |
| **C** Explainability (reports, strengths, gaps, improvement suggestions) | [formatting.py](formatting.py), [explainability](docs/agent-design.md#explainability) |
| Submission: state machine diagram | [docs/state-machine.md](docs/state-machine.md), [docs/diagrams/state_machine.mmd](docs/diagrams/state_machine.mmd) |
| Submission: 5+ test scenarios | [tests/test_conversations.py](tests/test_conversations.py), [docs/test-scenarios.md](docs/test-scenarios.md) |
| Submission: demo video | [docs/demo-video-script.md](docs/demo-video-script.md) (script; the recording itself is not included) |

## Repository layout

```text
matching_agent.py      LangGraph agent (state, nodes, routing, MatchingAgent wrapper)
agent_tools/           fs_tools, rag, analysis (scoring, refinement, compare, interview), skills vocabulary
formatting.py          Markdown renderers for replies
chat_cli.py / api.py   CLI chat and FastAPI web chat
streamlit_app.py       Optional Streamlit frontend for the API
gradio_app.py          Optional Gradio frontend for the API
ui_client.py           Shared HTTP client for the UI frontends
demo.py                Health check + scripted demo of all 11 flows
generate_resumes.py    Deterministic synthetic resume generator
data/resumes/          100 sample resumes
tests/                 Conversation-flow and API tests
infra/                 Modular Terraform (root module + modules/ + environments/*.tfvars)
.github/workflows/     Reusable GitHub Actions templates (_*.yml) + ci.yml / deploy.yml
pipelines/             Azure DevOps pipeline + step templates
docs/                  Detailed documentation
```

## Documentation

- [Architecture](docs/architecture.md)
- [Agent design: state, tools, scoring, explainability](docs/agent-design.md)
- [State machine diagram](docs/state-machine.md)
- [Usage guide and example conversations](docs/usage.md)
- [Test scenarios](docs/test-scenarios.md)
- [Azure infrastructure (Terraform)](docs/infrastructure.md)
- [CI/CD pipelines and templates](docs/pipelines.md)
- [Deployment runbook](docs/deployment.md)
- [Demo video script](docs/demo-video-script.md)
- [Limitations and extension ideas](docs/limitations.md)
