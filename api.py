"""Minimal web chat + JSON API so the agent can be hosted (Azure Container Apps)."""
from __future__ import annotations

import os
import uuid

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from matching_agent import MatchingAgent

app = FastAPI(title="Agentic Profile Matching")
_sessions: dict[str, MatchingAgent] = {}
RESUME_DIR = os.environ.get("RESUME_DIR")


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.post("/chat")
def chat(req: ChatRequest) -> dict:
    sid = req.session_id or str(uuid.uuid4())
    agent = _sessions.setdefault(sid, MatchingAgent(RESUME_DIR))
    return {"session_id": sid, "reply": agent.chat(req.message), "trace": agent.trace}


PAGE = """<!doctype html><meta charset=utf-8><title>Agentic Profile Matching</title>
<body style="font-family:system-ui;max-width:900px;margin:2rem auto">
<h2>Agentic Profile Matching</h2><pre id=log style="white-space:pre-wrap;background:#f5f5f5;padding:1rem;min-height:300px"></pre>
<form id=f><input id=m style="width:80%" placeholder="Find me candidates with React and 3+ years experience"><button>Send</button></form>
<script>let sid=null;f.onsubmit=async e=>{e.preventDefault();const t=m.value;m.value='';log.textContent+='\\nyou> '+t+'\\n';
const r=await(await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:t,session_id:sid})})).json();
sid=r.session_id;log.textContent+='\\nagent>\\n'+r.reply+'\\n'};</script>"""


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return PAGE
