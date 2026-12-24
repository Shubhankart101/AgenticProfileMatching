"""Generate a deterministic corpus of synthetic resumes (default: 100) for the agent to search."""
from __future__ import annotations

import argparse
import random
from pathlib import Path

FIRST = """John Jane Aarav Priya Rahul Sneha Vikram Ananya Arjun Diya Karan Meera Rohan Isha Aditya Kavya Nikhil Pooja
Siddharth Neha Amit Riya Varun Tanya Manish Shreya Deepak Anjali Suresh Divya Harsh Nisha Gaurav Swati Rajat Pallavi
Mohit Simran Kunal Ritu Akash Lavanya Yash Bhavna Tarun Sana Ishaan Zoya Dev Mira Omar Leila Chen Mei Hiro Yuki
Liam Emma Noah Olivia Lucas Sophia Mason Ava Ethan Mia Logan Amelia Jacob Harper Owen Ella Caleb Grace Isaac Chloe
Nathan Lily Adam Zara Felix Nora Hugo Alice Leo Ruby Oscar Ivy Max Iris Theo Jade Ravi Anika Sanjay Tara Vivek Uma
Naveen Rhea Pranav Sara Kabir Aisha""".split()
LAST = ["Smith", "Doe", "Sharma", "Patel", "Singh", "Gupta", "Kumar", "Reddy", "Nair", "Iyer", "Khan", "Das",
        "Mehta", "Joshi", "Rao", "Chopra", "Verma", "Bose", "Menon", "Kapoor", "Lee", "Garcia", "Brown", "Wilson"]

ARCHETYPES = {
    "Frontend Engineer": (["React", "TypeScript", "JavaScript", "HTML/CSS"], ["Redux", "GraphQL", "Node.js", "Docker"]),
    "Backend Engineer": (["Python", "SQL", "PostgreSQL"], ["Django", "FastAPI", "Flask", "Docker", "AWS", "Kubernetes", "Java"]),
    "Full Stack Engineer": (["React", "Node.js", "JavaScript", "SQL"], ["TypeScript", "MongoDB", "Docker", "AWS", "GraphQL"]),
    "Data Scientist": (["Python", "Machine Learning", "Data Analysis"], ["PyTorch", "TensorFlow", "NLP", "SQL"]),
    "ML Engineer": (["Python", "PyTorch", "Machine Learning"], ["NLP", "LangChain", "Docker", "Kubernetes", "AWS", "Azure"]),
    "DevOps Engineer": (["Docker", "Kubernetes", "CI/CD", "Linux"], ["Terraform", "AWS", "Azure", "Bicep", "Python"]),
    "Java Developer": (["Java", "Spring Boot", "SQL"], ["PostgreSQL", "Docker", "Kubernetes", "AWS"]),
}
COMPANIES = ["Acme", "Globex", "Initech", "Umbrella", "Hooli", "Stark Labs", "Wayne Tech", "Vandelay", "Soylent", "Cyberdyne"]
LEVELS = [(0, 2, "Junior"), (2, 5, ""), (5, 8, "Senior"), (8, 15, "Lead")]
EDU = ["B.Tech Computer Science", "M.Tech Computer Science", "B.Sc Information Technology", "MCA", "M.S. Data Science"]
CITIES = ["Bengaluru", "Hyderabad", "Pune", "Mumbai", "Delhi", "Remote", "London", "Berlin"]

# Fixed profiles so documented example questions ("John vs Jane") always work.
OVERRIDES = {
    "John": ("Frontend Engineer", 3, ["React", "TypeScript", "JavaScript", "HTML/CSS"]),
    "Jane": ("Frontend Engineer", 5, ["React", "Redux", "TypeScript", "Node.js", "GraphQL"]),
}


def _resume(rng: random.Random, name: str) -> str:
    first = name.split()[0]
    archetype, years, skills = OVERRIDES.get(first, (None, None, None))
    if archetype is None:
        archetype = rng.choice(list(ARCHETYPES))
        core, extra = ARCHETYPES[archetype]
        years = rng.randint(1, 12)
        skills = [s for s in core if rng.random() < 0.85] + rng.sample(extra, rng.randint(1, min(3, len(extra))))
    level = next(lbl for lo, hi, lbl in LEVELS if lo <= years < hi)
    title = f"{level} {archetype}".strip()
    history, year, remaining = [], 2025, years
    while remaining > 0:
        span = min(remaining, rng.randint(1, 4))
        used = rng.sample(skills, min(len(skills), rng.randint(2, 3)))
        history.append(
            f"- {title}, {rng.choice(COMPANIES)} ({year - span}-{year}): delivered production features using {', '.join(used)}"
        )
        year -= span
        remaining -= span
    summary = f"{archetype} with {years} years of experience in {', '.join(skills[:3])}."
    return "\n".join([
        f"Name: {name}", f"Title: {title}", f"Experience: {years} years", f"Location: {rng.choice(CITIES)}",
        f"Education: {rng.choice(EDU)}", f"Skills: {', '.join(skills)}", f"Summary: {summary}", "", "Work History:", *history, "",
    ])


def generate(out_dir: str | Path, count: int = 100, seed: int = 42) -> int:
    rng = random.Random(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    firsts = FIRST[:count]
    for i, first in enumerate(firsts, 1):
        name = f"{first} {'Smith' if first == 'John' else 'Doe' if first == 'Jane' else rng.choice(LAST)}"
        (out / f"cand_{i:03d}.txt").write_text(_resume(rng, name), encoding="utf-8")
    return len(firsts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(Path(__file__).parent / "data" / "resumes"))
    ap.add_argument("--count", type=int, default=100)
    args = ap.parse_args()
    print(f"Generated {generate(args.out, args.count)} resumes in {args.out}")
