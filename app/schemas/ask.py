from typing import Literal

from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str
    source_ids: list[int]
    needs_human_support: bool


class AgentResponse(BaseModel):
    answer: str
    ticket_id: int | None


class AgentRequest(BaseModel):
    question: str
    thread_id: str


class WorkflowResponse(BaseModel):
    category: Literal["knowledge", "billing"]
    answer: str
