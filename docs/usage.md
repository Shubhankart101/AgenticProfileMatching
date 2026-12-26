# Usage guide

## Setup

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
```

## Scripted demo - `demo.py`

```powershell
python demo.py                # health check, then all 6 flows with reasoning trace
python demo.py --check-only   # health check only (exit code 1 if any check fails)
python demo.py --no-health-check
python demo.py --flow 3       # one flow (1-6)
python demo.py --verbose     # full replies + reasoning trace (default output is compact)
python demo.py --interactive  # chat afterwards
```

## Interactive chat - `chat_cli.py`

```powershell
python chat_cli.py --trace              # show the agent's reasoning after each reply
python chat_cli.py --resumes C:\my\cvs  # use your own resume directory
```

Commands: `/trace` (show last reasoning), `/reset` (new conversation), `/quit`.

## Web chat / API - `api.py`

```powershell
uvicorn api:app --reload
curl -X POST localhost:8000/chat -H "Content-Type: application/json" `
     -d '{"message":"Find me candidates with React and 3+ years experience"}'
```

Reuse the returned `session_id` in later requests to continue the conversation. `GET /healthz` is the liveness endpoint.

## Streamlit and Gradio frontends

Install the optional UI dependencies with `pip install -r requirements-ui.txt`.
`demo.py` can start the API and either frontend together:

```powershell
python demo.py --ui streamlit
# Or:
python demo.py --ui gradio
```

Open the frontend URL printed in the terminal. Press Ctrl+C to stop both
processes. To start them independently instead:

```powershell
uvicorn api:app --reload
streamlit run streamlit_app.py
# Or:
python gradio_app.py
```

Both frontends use the FastAPI `/chat` endpoint and maintain the conversation's
session ID; each reply also includes the agent's reasoning trace. Set
`AGENT_API_URL` before launching a frontend independently to point it at a
different API host.

## What you can say

| Intent | Examples |
|---|---|
| Search | `Find me candidates with React and 3+ years experience`; or paste a full job description |
| Refine | `Also need Docker`, `At least 6 years`, `Make TypeScript nice to have`, `Drop Kubernetes` |
| Compare | `Compare the top 3 matches side by side`, `Compare John and Jane` |
| Explain | `Why did John rank higher than Jane?` |
| Report | `Show the report for Jane`, `...for the 3rd candidate`, `How can the borderline candidates improve?` |
| Interview | `Generate interview questions for John` (defaults to the top candidate) |
| Decide | `Give me the final recommendation` |

Job descriptions: lines under `Nice to have:` / containing `preferred`, `bonus`, `a plus` become nice-to-have; everything else is a must-have. Supported skills are listed in [agent_tools/skills.py](../agent_tools/skills.py) - add a skill and its aliases there to extend the vocabulary.

## Example session

```text
you> Find me candidates with React and 3+ years experience
agent> ## Match report ... Round 1 screened 100 resumes -> top 10 ... | 1 | John Smith | ... | HIRE |

you> Also need Docker and at least 6 years
agent> **Requirement changes:** 'Docker' is now a must-have; minimum experience set to 6+ years
       **Ranking changes:** - John Smith: #1 -> ... - <new entrant>: entered the top 10 at #2 ...

you> Why did John rank higher than Jane?
agent> ## Why John Smith ranks above Jane Doe ... Factor comparison ...
```
