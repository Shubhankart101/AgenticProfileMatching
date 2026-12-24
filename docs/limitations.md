# Limitations and extension ideas

## Known limitations

- **Rule-based language understanding.** Intent classification and requirement extraction use regexes and a fixed skill vocabulary ([skills.py](../agent_tools/skills.py)). Unknown skills are ignored; unusual phrasing may be misclassified.
- **Resume format.** Expects the simple `Key: value` + `Work History:` text format; PDFs/DOCX are not parsed.
- **Synthetic data.** The 100 resumes are generated; results illustrate the mechanics, not real hiring quality.
- **Scoring is heuristic.** Weights and thresholds (`WEIGHTS`, `HIRE_THRESHOLD`, `BORDERLINE_THRESHOLD` in [analysis.py](../agent_tools/analysis.py)) are not calibrated against real outcomes and carry no fairness analysis. Use as decision support, not a decision-maker.
- **In-memory conversations.** `MemorySaver` is per process; multiple replicas or restarts lose sessions. Swap in a persistent checkpointer (SQLite/Postgres/Redis) and raise `maxReplicas` to scale out.
- **Azure assets not exercised live.** The Terraform passes `terraform fmt` and `terraform validate`, but no `plan`/`apply` was run against a subscription; the Azure DevOps pipeline is likewise untested against a real organisation.

## Extension ideas

- Add an LLM (e.g. Azure OpenAI) for requirement extraction and report prose, keeping the deterministic scorer for ranking.
- Embedding-based retrieval replacing TF-IDF.
- Persistent checkpointer and a resume store on Azure Files / Blob.
- Bias/fairness checks (strip names and locations before scoring).
