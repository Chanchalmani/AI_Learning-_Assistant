from uuid import uuid4

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    roadmap_id: str
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid4()))
    response: str
    follow_up_questions: list[str] = Field(default_factory=list)
