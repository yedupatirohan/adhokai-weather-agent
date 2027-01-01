
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The user's weather-related question.",
    )
    session_id: str | None = Field(
        default=None,
        description="Existing conversation session ID. Leave empty to start a new session.",
    )


class ChatResponse(BaseModel):
    session_id: str
    answer: str


class HealthResponse(BaseModel):
    status: str
    message: str
