"""Skill vocabulary and detection shared by the tools."""
from __future__ import annotations

import re

SKILLS: dict[str, list[str]] = {
    "React": ["react", "reactjs", "react.js"],
    "Redux": ["redux"],
    "TypeScript": ["typescript"],
    "JavaScript": ["javascript", "js"],
    "HTML/CSS": ["html", "css", "html5", "css3"],
    "GraphQL": ["graphql"],
    "Node.js": ["node.js", "nodejs", "node"],
    "Python": ["python"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi"],
    "Java": ["java"],
    "Spring Boot": ["spring boot", "spring"],
    "Golang": ["golang"],
    "SQL": ["sql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MongoDB": ["mongodb"],
    "Machine Learning": ["machine learning", "ml"],
    "NLP": ["nlp", "natural language processing"],
    "PyTorch": ["pytorch"],
    "TensorFlow": ["tensorflow"],
    "LangChain": ["langchain"],
    "LangGraph": ["langgraph"],
    "Data Analysis": ["data analysis", "pandas"],
    "AWS": ["aws"],
    "Azure": ["azure"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform"],
    "Bicep": ["bicep"],
    "CI/CD": ["ci/cd", "cicd"],
    "Linux": ["linux"],
}

_PATTERNS = {
    skill: re.compile(
        r"(?<![\w+#.])(?:" + "|".join(re.escape(a) for a in aliases) + r")(?![\w+#]|\.\w)",
        re.IGNORECASE,
    )
    for skill, aliases in SKILLS.items()
}


def find_skills(text: str) -> list[str]:
    """Return canonical skills mentioned in text, ordered by first appearance."""
    hits = []
    for skill, pattern in _PATTERNS.items():
        match = pattern.search(text)
        if match:
            hits.append((match.start(), skill))
    return [skill for _, skill in sorted(hits)]
