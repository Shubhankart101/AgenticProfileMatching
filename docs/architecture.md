# Architecture

```mermaid
flowchart LR
    User([Recruiter]) -->|natural language| UI[chat_cli.py / api.py]
    UI --> Agent[MatchingAgent<br/>LangGraph + MemorySaver]
    Agent --> Tools[agent_tools]
    Tools --> FS[fs_tools<br/>list / read / search / info]
    Tools --> RAG[rag<br/>TF-IDF index]
    Tools --> AN[analysis<br/>requirements, scoring,<br/>compare, interview]
    FS --> Data[(data/resumes/*.txt)]
    RAG --> Data
```

## Components

| Component | Responsibility |
|---|---|
| `matching_agent.py` | Defines `AgentState`, graph nodes, conditional routing and the `MatchingAgent` wrapper. One `chat()` call = one graph invocation on a persistent thread. |
| `agent_tools/fs_tools.py` | Sandboxed file access to the resume directory (path traversal is rejected) and resume parsing. |
| `agent_tools/rag.py` | In-memory TF-IDF cosine retriever, rebuilt when the resume directory changes. |
| `agent_tools/analysis.py` | Requirement extraction, mid-conversation refinement, scoring/recommendation, comparison, interview questions. |
| `agent_tools/skills.py` | Canonical skill vocabulary with aliases (`k8s` -> Kubernetes, `reactjs` -> React ...). |
| `formatting.py` | Turns structured results into Markdown replies. |
| `api.py` | FastAPI `/chat`, `/healthz` and a minimal HTML chat page, used in the container. |

## Conversation memory

LangGraph's `MemorySaver` checkpointer stores state per `thread_id`. Each user message is appended to `messages`; requirements, ranking and the last report persist between turns, which is what allows follow-ups such as *"Compare the top 3"* or *"Why did John rank higher than Jane?"* to work without repeating the job description. Memory is in-process: a restart (or a second replica) starts a fresh conversation - see [limitations](limitations.md).

## Hosting topology

```mermaid
flowchart LR
    GH[GitHub Actions / Azure DevOps] -->|az deployment sub create| ARM[Azure Resource Manager]
    GH -->|az acr build| ACR[(Container Registry)]
    ARM --> RG[Resource group]
    RG --> ACR
    RG --> ID[User-assigned identity<br/>AcrPull]
    RG --> LAW[Log Analytics + App Insights]
    RG --> CAE[Container Apps environment]
    CAE --> CA[Container App :8000]
    ID -. pulls image .-> ACR
```

Details: [infrastructure](infrastructure.md), [pipelines](pipelines.md).
