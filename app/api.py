"""HTTP API exposing the support agent.

FastAPI app with one endpoint:
- POST /chat: takes a question and an optional thread_id, runs the agent,
  returns the answer and the thread_id to reuse for the next turn.
Request/response schemas validated with Pydantic.
Run: uvicorn app.api:app --reload
"""
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.agent import ask

app = FastAPI(title="Support Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    question: str
    thread_id: str | None = None


class ChatResponse(BaseModel):
    answer: str
    thread_id: str


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    thread_id = request.thread_id or str(uuid.uuid4())
    answer = ask(request.question, thread_id)
    return ChatResponse(answer=answer, thread_id=thread_id)
