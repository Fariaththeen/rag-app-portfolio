"""
API Request and Response Models
Pydantic models for input validation, security, and metrics response structure.
"""

from pydantic import BaseModel, Field
from datetime import datetime, timezone


class SourceInfo(BaseModel):
    content: str
    source: str


class ChatRequest(BaseModel):
    """Incoming chat request."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="The user's question for the portfolio assistant",
    )
    session_id: str = Field(default="default", description="Conversation thread or session ID")


class ChatResponse(BaseModel):
    """Chat response returned to the client."""

    answer: str
    rewritten_question: str
    sources: list[SourceInfo]
    session_id: str
    model_used: str = "primary"
    cached: bool = False
    processing_time_ms: float = 0.0
    security_notes: list[str] = Field(default_factory=list)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    environment: str = "development"
    version: str = "1.0.0"
    checks: dict = {}


class MetricsResponse(BaseModel):
    """Metrics endpoint response."""

    total_requests: int
    total_errors: int
    error_rate: str
    avg_latency_ms: float
    cache_hit_rate: str
    total_input_tokens: int
    total_output_tokens: int


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str
    detail: str | None = None
