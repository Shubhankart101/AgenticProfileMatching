"""Scripted demo of the Agentic Profile Matching agent.

    python demo.py                 # health check, then all scripted conversation flows
    python demo.py --check-only    # only the application health check (exit code 1 on failure)
    python demo.py --no-health-check
    python demo.py --flow 2        # run a single flow
    python demo.py --verbose       # full replies plus the agent reasoning trace
    python demo.py --interactive   # drop into the chat CLI afterwards
    python demo.py --ui streamlit  # launch the Streamlit frontend and API
    python demo.py --ui gradio     # launch the Gradio frontend and API
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from agent_tools import (
    extract_requirements,
    get_file_info,
    list_directory,
    rag_search,
    read_file,
    search_files,
)
from generate_resumes import generate
from matching_agent import MatchingAgent, build_graph

RESUMES = Path(__file__).parent / "data" / "resumes"

JD = """Senior Backend Engineer
Requirements:
- 5+ years of experience building services in Python
- Strong SQL and PostgreSQL skills
- Docker and AWS in production
Nice to have:
- Kubernetes
- FastAPI
"""

FLOWS: list[tuple[str, list[str]]] = [
    ("Natural-language search", [
        "Find me candidates with React and 3+ years experience",
        "Compare the top 3 matches side by side",
        "Why did John rank higher than Jane?",
    ]),
    ("Full job description with must-have vs nice-to-have", [JD, "Show the report for the top candidate"]),
    ("Iterative refinement with ranking changes", [
        "Find me candidates with Python and 3+ years experience",
        "Also need Docker and at least 6 years",
        "Make Docker nice to have and drop the experience bar to 4 years",
    ]),
    ("Multi-round screening and final recommendation", [
        "Find ML engineers with Python, PyTorch and Machine Learning, 4+ years",
        "Give me the final recommendation",
    ]),
    ("Explainability: strengths, gaps, improvement suggestions", [
        "Find candidates with Kubernetes, Terraform and Azure, 5+ years",
        "How can the borderline candidates improve?",
        "Show the report for the 3rd candidate",
    ]),
    ("Interview question generation", [
        "Find me full stack developers with React and Node.js, 3+ years",
        "Generate interview questions for Jane",
    ]),
    ("DevOps / cloud hiring with strict requirements", [
        "Find candidates with AWS, Terraform and Docker, 5+ years",
        "Also need Kubernetes",
        "Give me the final recommendation",
    ]),
    ("Data engineering search and side-by-side comparison", [
        "Find data engineers with Python, SQL and AWS, 4+ years",
        "Compare the top 3 matches side by side",
        "Show the report for the top candidate",
    ]),
    ("Loosening requirements when no one fits", [
        "Find candidates with Kubernetes, Machine Learning and Java, 12+ years",
        "Drop the experience bar to 3 years",
        "Make Java nice to have",
    ]),
    ("Named-candidate deep dive and interview prep", [
        "Find me candidates with Python and 3+ years experience",
        "Show the report for John Smith",
        "Generate interview questions for John",
        "Why did John rank higher than Jane?",
    ]),
    ("Frontend search, improvement advice and help", [
        "Find frontend developers with React, TypeScript and CSS, 3+ years",
        "How can the borderline candidates improve?",
        "help",
    ]),
]


MAX_REPLY_LINES = 7


def _compact(reply: str) -> str:
    lines = [ln for ln in reply.splitlines() if ln.strip()]
    if len(lines) <= MAX_REPLY_LINES:
        return "\n".join(lines)
    return "\n".join(lines[:MAX_REPLY_LINES] + [f"  ... (+{len(lines) - MAX_REPLY_LINES} more lines, use --verbose)"])


def run_flow(number: int, title: str, turns: list[str], verbose: bool) -> None:
    print(f"\n{'=' * 78}\nFLOW {number}: {title}\n{'=' * 78}")
    agent = MatchingAgent(RESUMES)
    for turn in turns:
        shown = turn if "\n" not in turn else turn.splitlines()[0] + " ... (full JD)"
        print(f"\nyou> {shown}")
        reply = agent.chat(turn)
        if verbose:
            print("\n[agent reasoning]\n" + "\n".join(f"  . {t}" for t in agent.trace) + "\n")
        print(reply if verbose else _compact(reply))


def health_check() -> bool:
    """Verify data, tools, graph and a live HTTP server; print a PASS/FAIL line per check."""
    results: list[tuple[str, bool, str]] = []

    def check(name: str, fn) -> None:
        start = time.perf_counter()
        try:
            detail = fn()
            ok = True
        except Exception as exc:  # report any failure instead of aborting the demo
            detail, ok = f"{type(exc).__name__}: {exc}", False
        results.append((name, ok, detail))
        print(f"  [{'PASS' if ok else 'FAIL'}] {name:<34} {detail}  ({(time.perf_counter() - start) * 1000:.0f} ms)")

    print(f"\n{'=' * 78}\nAPPLICATION HEALTH CHECK\n{'=' * 78}")
    print(f"  Python {sys.version.split()[0]} on {sys.platform}; resumes: {RESUMES}")

    def resumes():
        n = len(list_directory(RESUMES))
        assert n >= 100, f"expected >= 100 resumes, found {n}"
        return f"{n} resumes found"

    def fs():
        first = list_directory(RESUMES)[0]
        info = get_file_info(first, RESUMES)
        assert search_files("React", RESUMES), "keyword search returned nothing"
        return f"read/info/search ok ({first}, {info['size_bytes']} bytes)"

    def traversal():
        try:
            read_file("../README", RESUMES)
        except PermissionError:
            return "path traversal rejected"
        raise AssertionError("path traversal was allowed")

    def rag():
        hit = rag_search("Kubernetes Terraform DevOps", 3, RESUMES)[0]
        assert hit["score"] > 0
        return f"top hit {hit['name']} (score {hit['score']})"

    def tools():
        reqs = extract_requirements("Python 5+ years\nNice to have: Docker")
        assert reqs["must_have"] == ["Python"] and reqs["nice_to_have"] == ["Docker"] and reqs["min_years"] == 5
        return f"extract_requirements -> {reqs['must_have']} / {reqs['nice_to_have']} / {reqs['min_years']:g}+ yrs"

    def graph():
        nodes = sorted(n for n in build_graph(RESUMES).get_graph().nodes if not n.startswith("__"))
        assert len(nodes) == 6, nodes
        return "nodes: " + ", ".join(nodes)

    def agent_turn():
        agent = MatchingAgent(RESUMES)
        agent.chat("Find me candidates with React and 3+ years experience")
        state = agent.state
        assert state["screened_count"] >= 100 and len(state["shortlist"]) == 10
        return f"screened {state['screened_count']} -> shortlist {len(state['shortlist'])}, top: {state['shortlist'][0]['name']}"

    check("Resume corpus", resumes)
    check("File-system tools", fs)
    check("Path-traversal guard", traversal)
    check("RAG search", rag)
    check("Requirement extraction", tools)
    check("LangGraph compiled", graph)
    check("Agent end-to-end turn", agent_turn)
    check("HTTP server (/healthz, /chat, /)", _check_http)

    failed = [name for name, ok, _ in results if not ok]
    print(f"\n  Result: {len(results) - len(failed)}/{len(results)} checks passed"
          + (f" - FAILED: {', '.join(failed)}" if failed else " - application is running correctly"))
    return not failed


def _check_http() -> str:
    """Start the real FastAPI app with uvicorn on a free port and exercise it over HTTP."""
    port = _free_port()
    env = {**os.environ, "RESUME_DIR": str(RESUMES)}
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=Path(__file__).parent, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.time() + 30
        while True:
            try:
                with urllib.request.urlopen(f"{base}/healthz", timeout=2) as r:
                    health = json.load(r)
                break
            except OSError:
                if proc.poll() is not None or time.time() > deadline:
                    raise RuntimeError("server did not start: " + (proc.stderr.read().decode()[-300:] if proc.stderr else "")) from None
                time.sleep(0.3)

        def post(message: str, sid: str | None = None) -> dict:
            body = json.dumps({"message": message, "session_id": sid}).encode()
            req = urllib.request.Request(f"{base}/chat", body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)

        first = post("Find me candidates with React and 3+ years experience")
        second = post("Compare the top 3 matches side by side", first["session_id"])
        assert "Match report" in first["reply"] and "Side-by-side comparison" in second["reply"]
        with urllib.request.urlopen(f"{base}/", timeout=5) as r:
            assert r.status == 200
        return f"{base} healthz={health['status']}, 2-turn session ok ({len(first['trace'])}+{len(second['trace'])} trace steps)"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _run_ui(frontend: str) -> None:
    """Run the selected UI together with a local API server until it exits."""
    root = Path(__file__).parent
    api_url = f"http://127.0.0.1:{_free_port()}"
    env = {
        **os.environ,
        "AGENT_API_URL": api_url,
        "RESUME_DIR": str(RESUMES),
    }
    api_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api:app", "--host", "127.0.0.1",
         "--port", api_url.rsplit(":", 1)[1], "--log-level", "warning"],
        cwd=root,
        env=env,
    )
    ui_proc: subprocess.Popen | None = None
    try:
        deadline = time.time() + 30
        while True:
            try:
                with urllib.request.urlopen(f"{api_url}/healthz", timeout=2):
                    break
            except OSError:
                if api_proc.poll() is not None:
                    raise RuntimeError("API server exited before it became ready") from None
                if time.time() > deadline:
                    raise RuntimeError("Timed out waiting for the API server") from None
                time.sleep(0.3)

        if frontend == "streamlit":
            command = [sys.executable, "-m", "streamlit", "run", "streamlit_app.py"]
        else:
            command = [sys.executable, "gradio_app.py"]
        print(f"API running at {api_url}; launching {frontend}. Press Ctrl+C to stop.", flush=True)
        ui_proc = subprocess.Popen(command, cwd=root, env=env)
        return_code = ui_proc.wait()
        if return_code:
            raise SystemExit(return_code)
    finally:
        for proc in (ui_proc, api_proc):
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flow", type=int, help="Run only this flow number (1-%d)" % len(FLOWS))
    ap.add_argument("--ui", choices=("streamlit", "gradio"), help="Launch a frontend and its local API server")
    ap.add_argument("--verbose", action="store_true", help="Show full replies and the agent reasoning trace")
    ap.add_argument("--no-trace", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--no-health-check", action="store_true", help="Skip the application health check")
    ap.add_argument("--check-only", action="store_true", help="Run only the health check")
    ap.add_argument("--interactive", action="store_true")
    args = ap.parse_args()

    if not RESUMES.exists() or not any(RESUMES.glob("*.txt")):
        print(f"Generating sample resumes in {RESUMES} ...")
        generate(RESUMES)

    if args.ui:
        _run_ui(args.ui)
        return

    healthy = True
    if not args.no_health_check or args.check_only:
        healthy = health_check()
    if args.check_only:
        sys.exit(0 if healthy else 1)

    for i, (title, turns) in enumerate(FLOWS, 1):
        if args.flow in (None, i):
            run_flow(i, title, turns, args.verbose and not args.no_trace)

    if args.interactive:
        from chat_cli import main as chat_main
        chat_main()
    if not healthy:
        sys.exit(1)


if __name__ == "__main__":
    main()
