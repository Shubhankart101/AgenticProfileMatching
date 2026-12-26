"""HTTP client shared by the optional UI frontends."""
from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = os.environ.get("AGENT_API_URL", "http://127.0.0.1:8000").rstrip("/")


def send_chat(message: str, session_id: str | None) -> tuple[str, str, list[str]]:
    request = Request(
        f"{API_URL}/chat",
        data=json.dumps({"message": message, "session_id": session_id}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=120) as response:
            result: dict[str, Any] = json.load(response)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Matching API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not connect to the Matching API at {API_URL}: {exc.reason}") from exc

    return result["reply"], result["session_id"], result["trace"]
