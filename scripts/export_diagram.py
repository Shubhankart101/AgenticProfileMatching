"""Export the LangGraph state machine to docs/diagrams/state_machine.mmd (Mermaid)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from matching_agent import build_graph  # noqa: E402

out = Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "state_machine.mmd"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(build_graph().get_graph().draw_mermaid(), encoding="utf-8")
print(f"Wrote {out}")
