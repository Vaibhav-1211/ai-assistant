from pydantic import BaseModel, Field, field_validator
from typing import Optional, Any
from uuid import uuid4


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="User question")
    session_id: Optional[str] = Field(default_factory=lambda: str(uuid4()))

    @field_validator("question")
    @classmethod
    def strip_and_require_non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Question must not be empty or whitespace")
        return v


class AskResponse(BaseModel):
    answer: str
    session_id: str
    action_taken: Optional[str] = None
    action_result: Optional[Any] = None
    tokens_used: Optional[int] = None


class HistoryMessage(BaseModel):
    role: str
    content: str


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]
    message_count: int
