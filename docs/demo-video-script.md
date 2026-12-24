# Demo video script (5-6 minutes)

The recording is a submission deliverable and is not included in this repository. Use `python demo.py` with the reasoning trace on.

| Time | Show | Say |
|---|---|---|
| 0:00 | README + [state machine](state-machine.md) | Graph: Parse JD -> Extract -> Search -> Rank -> Report -> Human feedback; follow-ups skip to feedback |
| 0:45 | `python demo.py --flow 1` | Natural-language search; point at `[agent reasoning]` (intent, requirements, round 1 count) |
| 1:45 | Same flow: compare + "Why did John rank higher than Jane?" | Explainability: factor-by-factor comparison |
| 2:45 | `python demo.py --flow 3` | Refinement: requirements change, ranking changes explained |
| 3:45 | `python demo.py --flow 4` and `--flow 5` | 100 -> 10 -> hire/no-hire; borderline improvement suggestions |
| 4:45 | `python demo.py --flow 6` | Interview questions |
| 5:15 | `docs/infrastructure.md`, `.github/workflows/deploy.yml` | Terraform modules and the two-stage pipeline |
| 5:45 | `python -m pytest -q` | Tests green |
