"""Conversation-flow tests: each test drives the compiled LangGraph agent end to end."""
import pytest

from agent_tools import extract_requirements, list_directory, rag_search, read_file, search_files
from generate_resumes import generate
from matching_agent import MatchingAgent


@pytest.fixture(scope="module")
def resume_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("resumes")
    assert generate(d) == 100
    return d


@pytest.fixture()
def agent(resume_dir):
    return MatchingAgent(resume_dir)


def test_flow1_natural_language_search_and_compare(agent):
    reply = agent.chat("Find me candidates with React and 3+ years experience")
    assert "**Must-have:** React" in reply and "3+ years" in reply
    shortlist = agent.state["shortlist"]
    assert len(shortlist) == 10 and agent.state["screened_count"] == 100
    assert all(e["years"] >= 3 and "React" in e["matched_must"] for e in shortlist if e["recommendation"] == "HIRE")
    table = agent.chat("Compare the top 3 matches side by side")
    for e in shortlist[:3]:
        assert e["name"] in table


def test_flow2_job_description_splits_must_and_nice(agent):
    jd = "Backend Engineer\nRequirements:\n- 5+ years Python\n- Docker\nNice to have:\n- Kubernetes\n"
    reqs = extract_requirements(jd)
    assert reqs["must_have"] == ["Python", "Docker"] and reqs["nice_to_have"] == ["Kubernetes"] and reqs["min_years"] == 5
    agent.chat(jd)
    assert agent.state["requirements"] == reqs


def test_flow3_refinement_reranks_and_explains_changes(agent):
    agent.chat("Find me candidates with Python and 3+ years experience")
    before = [e["id"] for e in agent.state["shortlist"]]
    reply = agent.chat("Also need Docker and at least 6 years")
    state = agent.state
    assert state["requirements"]["must_have"] == ["Python", "Docker"] and state["requirements"]["min_years"] == 6
    assert "Ranking changes" in reply and [e["id"] for e in state["shortlist"]] != before
    reply = agent.chat("Make Docker nice to have and drop the experience bar to 4 years")
    assert agent.state["requirements"]["nice_to_have"] == ["Docker"] and agent.state["requirements"]["min_years"] == 4
    assert "removed" not in reply  # years change must not be treated as removing a skill


def test_flow4_why_one_candidate_outranks_another(agent):
    agent.chat("Find me candidates with React and 3+ years experience")
    ranks = {e["name"].split()[0]: e["rank"] for e in agent.state["shortlist"]}
    reply = agent.chat("Why did John rank higher than Jane?")
    assert "John Smith" in reply and "Jane Doe" in reply and "Factor comparison" in reply
    if ranks.get("John", 99) < ranks.get("Jane", 99):
        assert "Why John Smith ranks above Jane Doe" in reply


def test_flow5_multi_round_screening_and_final_recommendation(agent):
    agent.chat("Find candidates with Kubernetes, Terraform and Azure, 5+ years")
    state = agent.state
    assert len(state["screen"]) == 10 and len(state["shortlist"]) == 10
    assert {e["recommendation"] for e in state["shortlist"]} <= {"HIRE", "NO-HIRE"}
    final = agent.chat("Give me the final recommendation")
    assert "Final recommendation" in final
    border = agent.chat("How can the borderline candidates improve?")
    assert "Improvement suggestions" in border or "No borderline" in border


def test_flow6_interview_questions_and_state_history(agent):
    agent.chat("Find me full stack developers with React and Node.js, 3+ years")
    reply = agent.chat("Generate interview questions for Jane")
    assert "Screening questions for Jane Doe" in reply
    roles = [m["role"] for m in agent.state["messages"]]
    assert roles == ["user", "assistant", "user", "assistant"]
    assert any("generate_interview_questions" in t for t in agent.trace)


def test_unrecognised_first_message_asks_for_requirements(agent):
    assert "couldn't find any skills" in agent.chat("hello there")


def test_fs_and_rag_tools(resume_dir):
    assert len(list_directory(resume_dir)) == 100
    assert "John Smith" in read_file("cand_001", resume_dir)
    assert "cand_001" in search_files("john smith", resume_dir)
    with pytest.raises(PermissionError):
        read_file("../secrets", resume_dir)
    assert rag_search("Kubernetes Terraform DevOps", 3, resume_dir)[0]["score"] > 0
