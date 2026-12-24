"""File-system tools (Milestone 1) scoped to the resume directory."""
from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path

from .skills import find_skills

DEFAULT_RESUME_DIR = Path(
    os.environ.get("RESUME_DIR", Path(__file__).resolve().parent.parent / "data" / "resumes")
)


def _root(resume_dir: str | Path | None) -> Path:
    return Path(resume_dir) if resume_dir else DEFAULT_RESUME_DIR


def _resolve(name: str, resume_dir: str | Path | None) -> Path:
    root = _root(resume_dir).resolve()
    path = (root / (name if name.endswith(".txt") else f"{name}.txt")).resolve()
    if path.parent != root:
        raise PermissionError(f"Access outside the resume directory is not allowed: {name}")
    return path


def list_directory(resume_dir: str | Path | None = None) -> list[str]:
    """Return candidate ids (file stems) available in the resume directory."""
    root = _root(resume_dir)
    return sorted(p.stem for p in root.glob("*.txt")) if root.exists() else []


def read_file(candidate_id: str, resume_dir: str | Path | None = None) -> str:
    return _resolve(candidate_id, resume_dir).read_text(encoding="utf-8")


def search_files(keyword: str, resume_dir: str | Path | None = None) -> list[str]:
    """Case-insensitive keyword search; returns matching candidate ids."""
    pattern = re.compile(re.escape(keyword), re.IGNORECASE)
    return [cid for cid in list_directory(resume_dir) if pattern.search(read_file(cid, resume_dir))]


def get_file_info(candidate_id: str, resume_dir: str | Path | None = None) -> dict:
    path = _resolve(candidate_id, resume_dir)
    stat = path.stat()
    return {
        "id": path.stem,
        "path": str(path),
        "size_bytes": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
    }


def parse_resume(text: str, candidate_id: str) -> dict:
    """Parse the simple 'Key: value' resume format into a structured dict."""
    fields: dict[str, str] = {}
    history: list[str] = []
    in_history = False
    for line in text.splitlines():
        if line.strip().lower().startswith("work history"):
            in_history = True
            continue
        if in_history and line.strip().startswith("-"):
            history.append(line.strip().lstrip("- ").strip())
        elif ":" in line and not in_history:
            key, value = line.split(":", 1)
            fields[key.strip().lower()] = value.strip()
    years_match = re.search(r"\d+(?:\.\d+)?", fields.get("experience", ""))
    history_text = " ".join(history) + " " + fields.get("summary", "")
    return {
        "id": candidate_id,
        "name": fields.get("name", candidate_id),
        "title": fields.get("title", ""),
        "years": float(years_match.group()) if years_match else 0.0,
        "location": fields.get("location", ""),
        "education": fields.get("education", ""),
        "summary": fields.get("summary", ""),
        "skills": find_skills(fields.get("skills", "")),
        "history": history,
        "history_skills": find_skills(history_text),
        "text": text,
    }


def load_candidate(candidate_id: str, resume_dir: str | Path | None = None) -> dict:
    return parse_resume(read_file(candidate_id, resume_dir), candidate_id)


def load_all_candidates(resume_dir: str | Path | None = None) -> list[dict]:
    return [load_candidate(cid, resume_dir) for cid in list_directory(resume_dir)]
