"""LangGraph matching agent.

START -> parse_jd -> extract_requirements -> search_resumes -> rank_candidates
      -> generate_report -> human_feedback -> END

Follow-up turns (compare / explain / interview / ...) enter at parse_jd and jump straight to
human_feedback; refinements re-run the full pipeline. Conversation state persists per thread
through a LangGraph checkpointer.
"""
from __future__ import annotations

import operator
import re
import uuid
from pathlib import Path
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

import formatting as fmt
from agent_tools import (
    apply_refinement,
    compare_candidates,
    evaluate_candidate,
    extract_requirements,
    generate_interview_questions,
    list_directory,
    load_all_candidates,
    load_candidate,
    rag_search,
)

SCREEN_SIZE = 10
NUMBER_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


class AgentState(TypedDict, total=False):
    messages: Annotated[list[dict], operator.add]  # conversation history
    intent: str
    jd_text: str
    requirements: dict          # job requirements understanding
    req_changes: list[str]
    screen: list[dict]          # round 1 result
    shortlist: list[dict]       # rounds 2-3 result: ranked candidates with reasoning
    prev_ranks: dict
    screened_count: int
    report: str
    response: str
    reasoning: list[str]        # per-turn decision trace


def classify_intent(message: str, has_requirements: bool) -> str:
    low = message.lower()
    if not has_requirements:
        return "search"
    rules = [
        ("compare", r"\bcompare|side by side|head[- ]to[- ]head"),
        ("interview", r"interview|screening question"),
        ("explain", r"\bwhy\b|how come|explain"),
        ("detail", r"\breport\b|details?\b|tell me about|improv|suggest|strengths|gaps"),
        ("finalize", r"final|recommend|who should (we|i) hire|\bdecision\b"),
        ("search", r"^\s*(find|search|looking for|i need|we need)\b|job description|responsibilities|\bnew search\b"),
        ("refine", r"\balso\b|\binstead\b|\badd\b|\bneed\b|\bmust\b|\brequire|\bdrop\b|\bremove\b|\bignore\b|\bactually\b|"
                   r"at least|nice[- ]to[- ]have|\d\s*\+?\s*(years|yrs)|\bchange\b|\bonly\b|\bprefer"),
    ]
    for intent, pattern in rules:
        if re.search(pattern, low):
            return intent
    return "help"


def _top_n(message: str) -> int | None:
    m = re.search(r"top\s*(\d+|" + "|".join(NUMBER_WORDS) + r")", message.lower())
    if not m:
        return None
    return int(m.group(1)) if m.group(1).isdigit() else NUMBER_WORDS[m.group(1)]


def _ordinal(message: str) -> int | None:
    m = re.search(r"\b(\d+)(?:st|nd|rd|th)\b|\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\b", message.lower())
    if not m:
        return None
    words = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"]
    return int(m.group(1)) if m.group(1) else words.index(m.group(2)) + 1


def build_graph(resume_dir: str | Path | None = None):
    def mentioned_ids(message: str, shortlist: list[dict]) -> list[str]:
        """Resolve candidate names (full or first name) in message order; shortlist wins ties."""
        low = message.lower()
        everyone = [{"id": e["id"], "name": e["name"]} for e in shortlist] + [
            {"id": c["id"], "name": c["name"]} for c in load_all_candidates(resume_dir)
        ]
        hits: dict[str, int] = {}
        for person in everyone:
            for token in (person["name"].lower(), person["name"].split()[0].lower()):
                m = re.search(rf"\b{re.escape(token)}\b", low)
                if m and person["id"] not in hits:
                    hits[person["id"]] = m.start()
                    break
        seen_first: set[str] = set()
        ordered = []
        for cid, _ in sorted(hits.items(), key=lambda kv: kv[1]):
            first = next(p["name"].split()[0] for p in everyone if p["id"] == cid)
            if first not in seen_first:
                seen_first.add(first)
                ordered.append(cid)
        return ordered

    def evaluated(cid: str, state: AgentState) -> dict:
        for e in state.get("shortlist", []):
            if e["id"] == cid:
                return e
        return {**evaluate_candidate(load_candidate(cid, resume_dir), state["requirements"]), "rank": None}

    def parse_jd(state: AgentState) -> dict:
        message = state["messages"][-1]["content"]
        intent = classify_intent(message, bool(state.get("requirements")))
        update: dict = {"intent": intent, "reasoning": [f"parse_jd: classified message as '{intent}'"]}
        if intent == "search":
            update["jd_text"] = message
        return update

    def route_after_parse(state: AgentState) -> str:
        return "extract_requirements" if state["intent"] in ("search", "refine") else "human_feedback"

    def extract_requirements_node(state: AgentState) -> dict:
        message = state["messages"][-1]["content"]
        reasoning = list(state["reasoning"])
        if state["intent"] == "refine":
            reqs, changes = apply_refinement(state["requirements"], message)
            prev = {e["id"]: e["rank"] for e in state.get("shortlist", [])}
            reasoning.append(f"extract_requirements: refinement applied -> {changes or 'no requirement change'}")
        else:
            reqs, changes, prev = extract_requirements(state["jd_text"]), [], {}
            reasoning.append(
                f"extract_requirements: must={reqs['must_have']} nice={reqs['nice_to_have']} min_years={reqs['min_years']}"
            )
        update = {"requirements": reqs, "req_changes": changes, "prev_ranks": prev, "reasoning": reasoning}
        if not (reqs["must_have"] or reqs["nice_to_have"] or reqs["min_years"]):
            update["intent"] = "clarify"
        return update

    def route_after_extract(state: AgentState) -> str:
        return "human_feedback" if state["intent"] == "clarify" else "search_resumes"

    def search_resumes(state: AgentState) -> dict:
        """Round 1: fast screen of the whole corpus (skill list + experience + RAG similarity)."""
        reqs = state["requirements"]
        corpus = load_all_candidates(resume_dir)
        query = " ".join(reqs["must_have"] + reqs["nice_to_have"] + [state.get("jd_text", "")])
        sims = {h["id"]: h["score"] for h in rag_search(query, k=len(corpus) or 1, resume_dir=resume_dir)}
        top_sim = max(sims.values(), default=0) or 1.0
        target = reqs["min_years"] or 8.0

        def frac(skills: list[str], cand: dict) -> float:
            return sum(s in cand["skills"] for s in skills) / len(skills) if skills else 1.0

        screen = []
        for c in corpus:
            score = (0.45 * frac(reqs["must_have"], c) + 0.10 * frac(reqs["nice_to_have"], c)
                     + 0.20 * min(c["years"] / target, 1.0) + 0.25 * sims.get(c["id"], 0) / top_sim)
            screen.append({"id": c["id"], "name": c["name"], "screen_score": round(score, 4),
                           "similarity": sims.get(c["id"], 0) / top_sim})
        screen = sorted(screen, key=lambda s: s["screen_score"], reverse=True)[:SCREEN_SIZE]
        reasoning = state["reasoning"] + [
            f"search_resumes: round 1 screened {len(corpus)} resumes via skills + RAG -> top {len(screen)}: "
            + ", ".join(s["name"] for s in screen[:5]) + ("..." if len(screen) > 5 else "")
        ]
        return {"screen": screen, "screened_count": len(corpus), "reasoning": reasoning}

    def rank_candidates(state: AgentState) -> dict:
        """Rounds 2-3: deep analysis of the screened candidates, then hire/no-hire recommendation."""
        reqs = state["requirements"]
        scored = [evaluate_candidate(load_candidate(s["id"], resume_dir), reqs, s["similarity"]) for s in state["screen"]]
        scored.sort(key=lambda e: (e["score"], e["years"]), reverse=True)
        for i, e in enumerate(scored, 1):
            e["rank"] = i
        hires = sum(e["recommendation"] == "HIRE" for e in scored)
        reasoning = state["reasoning"] + [
            f"rank_candidates: round 2 deep-analysed {len(scored)} candidates; round 3 -> {hires} HIRE, "
            f"{sum(e['borderline'] for e in scored)} borderline"
        ]
        return {"shortlist": scored, "reasoning": reasoning}

    def generate_report(state: AgentState) -> dict:
        moves = []
        for e in state["shortlist"]:
            old = state.get("prev_ranks", {}).get(e["id"])
            if old and old != e["rank"]:
                moves.append(f"{e['name']}: #{old} -> #{e['rank']}")
            elif state.get("prev_ranks") and not old:
                moves.append(f"{e['name']}: entered the top {len(state['shortlist'])} at #{e['rank']}")
        dropped = [i for i in state.get("prev_ranks", {}) if i not in {e["id"] for e in state["shortlist"]}]
        moves += [f"{load_candidate(i, resume_dir)['name']}: dropped out of the shortlist" for i in dropped]
        total_moves = len(moves)
        if total_moves > 8:
            moves = moves[:8] + [f"...and {total_moves - 8} more"]
        report = fmt.render_report(state["requirements"], state["screened_count"], state["shortlist"],
                                   state.get("req_changes", []), moves)
        return {"report": report, "reasoning": state["reasoning"] + [f"generate_report: {total_moves} ranking change(s) explained"]}

    def human_feedback(state: AgentState) -> dict:
        """Compose the reply; follow-up intents are answered here using the stored ranking."""
        intent, message = state["intent"], state["messages"][-1]["content"]
        shortlist, reasoning = state.get("shortlist", []), list(state["reasoning"])
        ids = mentioned_ids(message, shortlist) if intent in ("compare", "explain", "interview", "detail") else []

        if intent == "clarify":
            text = ("I couldn't find any skills or experience requirements in that. "
                    "Tell me the role's skills and years of experience.\n\n" + fmt.HELP)
        elif intent in ("search", "refine"):
            text = state["report"] + "\n\n_Any feedback? You can refine requirements, compare candidates or ask why someone ranked where they did._"
        elif intent == "compare":
            top = _top_n(message)
            if top and not ids:
                ids = [e["id"] for e in shortlist[:top]]
            ids = ids if len(ids) >= 2 else [e["id"] for e in shortlist[:3]]
            reasoning.append(f"human_feedback: compare_candidates({ids})")
            text = fmt.render_comparison(compare_candidates(
                ids, state["requirements"], resume_dir, {e["id"]: e for e in shortlist}))
        elif intent == "explain":
            if len(ids) >= 2:
                reasoning.append(f"human_feedback: explaining ranking of {ids[:2]}")
                text = fmt.render_explain_pair(evaluated(ids[0], state), evaluated(ids[1], state))
            elif ids:
                text = fmt.render_candidate(evaluated(ids[0], state))
            else:
                text = "Which candidates should I explain? Name two, e.g. `Why did John rank higher than Jane?`"
        elif intent == "interview":
            cid = ids[0] if ids else (shortlist[0]["id"] if shortlist else None)
            reasoning.append(f"human_feedback: generate_interview_questions({cid})")
            name = load_candidate(cid, resume_dir)["name"]
            text = fmt.render_interview(name, generate_interview_questions(cid, state["requirements"], resume_dir))
        elif intent == "detail":
            if "borderline" in message.lower():
                border = [e for e in shortlist if e["borderline"]]
                text = "\n\n".join(fmt.render_candidate(e) for e in border) or "No borderline candidates in the current shortlist."
            else:
                nth = _ordinal(message)
                cid = ids[0] if ids else shortlist[min((nth or 1), len(shortlist)) - 1]["id"]
                text = fmt.render_candidate(evaluated(cid, state), heading=f"Match report: {load_candidate(cid, resume_dir)['name']}")
        elif intent == "finalize":
            text = fmt.render_final(shortlist)
        else:
            text = fmt.HELP
        reasoning.append(f"human_feedback: replied for intent '{state['intent']}'")
        return {"response": text, "report": state.get("report", ""), "reasoning": reasoning,
                "messages": [{"role": "assistant", "content": text}]}

    g = StateGraph(AgentState)
    g.add_node("parse_jd", parse_jd)
    g.add_node("extract_requirements", extract_requirements_node)
    g.add_node("search_resumes", search_resumes)
    g.add_node("rank_candidates", rank_candidates)
    g.add_node("generate_report", generate_report)
    g.add_node("human_feedback", human_feedback)
    g.add_edge(START, "parse_jd")
    g.add_conditional_edges("parse_jd", route_after_parse, ["extract_requirements", "human_feedback"])
    g.add_conditional_edges("extract_requirements", route_after_extract, ["search_resumes", "human_feedback"])
    g.add_edge("search_resumes", "rank_candidates")
    g.add_edge("rank_candidates", "generate_report")
    g.add_edge("generate_report", "human_feedback")
    g.add_edge("human_feedback", END)
    return g.compile(checkpointer=MemorySaver())


class MatchingAgent:
    """Thin conversational wrapper around the compiled graph."""

    def __init__(self, resume_dir: str | Path | None = None):
        self.resume_dir = resume_dir
        self.graph = build_graph(resume_dir)
        self.reset()

    def reset(self) -> None:
        self._config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    def chat(self, message: str) -> str:
        result = self.graph.invoke({"messages": [{"role": "user", "content": message}]}, self._config)
        return result["response"]

    @property
    def state(self) -> dict:
        return self.graph.get_state(self._config).values

    @property
    def trace(self) -> list[str]:
        return self.state.get("reasoning", [])


if __name__ == "__main__":
    print(f"{len(list_directory())} resumes available. Run `python chat_cli.py` for the chat interface.")
