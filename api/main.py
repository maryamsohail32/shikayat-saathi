"""FastAPI backend for Shikayat Saathi (Final Capstone).

Run:
    uvicorn api.main:app --reload --port 8000
Then open http://localhost:8000/docs

Endpoints:
    GET  /health            service status
    GET  /agents            Supervisor + sub-agents, roles and tools
    POST /chat              one chat turn (complaint or clarification
                            answer on the same thread_id = memory)
    POST /complaint         alias of /chat for complaint submission
    GET  /threads/{id}      checkpointed conversation state
    GET  /cases             saved cases from SQLite
"""
from __future__ import annotations

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException

from api.schemas import (AgentsResponse, ChatRequest, ChatResponse,
                         HealthResponse)
from core import db
from core.service import run_chat, thread_state
from core.supervisor import SUB_AGENTS

load_dotenv()

app = FastAPI(
    title="Shikayat Saathi API",
    description="LangGraph Supervisor multi-agent consumer complaint "
                "escalation assistant by Maryam Sohail Ahmed. "
                "Drafting and routing only: it does not submit "
                "complaints and is not legal advice.",
    version="capstone-1.0",
)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="shikayat-saathi",
                          version="capstone-1.0")


@app.get("/agents", response_model=AgentsResponse)
def agents() -> AgentsResponse:
    return AgentsResponse(
        supervisor="Supervisor Agent (core.supervisor): complaint parh "
                   "kar specialized sub-agents ko route karta hai aur "
                   "decision trace likhta hai.",
        sub_agents=SUB_AGENTS,
        checkpointer="LangGraph MemorySaver",
        memory="thread_id per conversation; clarification answer same "
               "thread par resume hota hai.",
    )


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    result = run_chat(request.message, tone=request.tone,
                      thread_id=request.thread_id)
    return ChatResponse(**result)


@app.post("/complaint", response_model=ChatResponse)
def complaint(request: ChatRequest) -> ChatResponse:
    return chat(request)


@app.get("/threads/{thread_id}", response_model=ChatResponse)
def get_thread(thread_id: str) -> ChatResponse:
    result = thread_state(thread_id)
    if result is None:
        raise HTTPException(status_code=404,
                            detail="Thread nahi mila. Pehle POST /chat "
                                   "se conversation shuru karein.")
    return ChatResponse(**result)


@app.get("/cases")
def cases():
    return {"cases": db.list_cases()}
