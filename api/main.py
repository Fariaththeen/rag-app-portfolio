"""
Production FastAPI Portfolio RAG Application
Integrates:
- Security Pipeline (Input sanitization, Prompt injection check, PII masking, Output validation)
- In-memory Response Cache (TTL-based deduplication)
- Rate limiting (slowapi)
- Structured JSON logging & Metrics collection
- Health & Monitoring Endpoints
"""

import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv

# Ensure src is in Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from rag_app.config import get_settings
from rag_app.pipeline import ask
from rag_app.security import SecurityPipeline
from rag_app.cache import ResponseCache
from rag_app.monitoring import get_logger, MetricsCollector, RequestTimer
from api.models import (
    ChatRequest, ChatResponse, SourceInfo,
    HealthResponse, MetricsResponse, ErrorResponse,
)

load_dotenv()

# === Global instances ===
security: SecurityPipeline = None
cache: ResponseCache = None
metrics: MetricsCollector = None
logger = get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup & shutdown lifecycle management.
    """
    global security, cache, metrics

    settings = get_settings()

    logger.info("Starting Production Portfolio RAG API...", extra={"extra_data": {
        "environment": settings.app_env,
        "primary_model": settings.primary_model,
        "rate_limit": settings.rate_limit,
    }})

    security = SecurityPipeline()
    cache = ResponseCache(ttl_seconds=settings.cache_ttl_seconds)
    metrics = MetricsCollector()

    logger.info("Security, Caching, and Monitoring initialized.")

    yield

    logger.info("Shutting down API...", extra={"extra_data": metrics.summary})


# === Rate Limiter ===
limiter = Limiter(key_func=get_remote_address)

# === FastAPI App ===
app = FastAPI(
    title="Production Portfolio RAG API",
    description="Production-ready conversational RAG API with security filters, response caching, and metrics.",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    """Handle rate limit exceeded errors."""
    logger.warning("Rate limit exceeded", extra={"extra_data": {
        "client_ip": get_remote_address(request),
    }})
    return JSONResponse(
        status_code=429,
        content={
            "error": "Rate limit exceeded",
            "detail": "Too many requests. Please slow down.",
        },
    )


# === Endpoints ===

@app.post("/ask", response_model=ChatResponse)
@limiter.limit(get_settings().rate_limit)
async def handle_query(request: Request, body: ChatRequest):
    """
    Main RAG Query Endpoint.

    Flow:
    1. Security check (Prompt injection & PII masking)
    2. Response Cache lookup
    3. RAG Pipeline execution
    4. Output validation
    5. Cache store
    6. Metrics recording & JSON logging
    """
    with RequestTimer() as timer:
        security_notes = []

        # ---- Step 1: Security Check (Input) ----
        is_allowed, cleaned_message, notes = security.check_input(body.question)
        security_notes.extend(notes)

        if not is_allowed:
            logger.warning("Request blocked by security", extra={"extra_data": {
                "reason": notes,
                "session_id": body.session_id,
            }})
            metrics.record_request(latency_ms=0, error=True)
            raise HTTPException(
                status_code=400,
                detail="Your message was blocked by security filters."
            )

        # ---- Step 2: Cache Lookup ----
        cache_key = f"{body.session_id}:{cleaned_message}"
        cached_payload = cache.get(cache_key)
        if cached_payload is not None:
            metrics.record_request(latency_ms=0, cache_hit=True)
            logger.info("Cache hit", extra={"extra_data": {"session_id": body.session_id}})
            return ChatResponse(
                answer=cached_payload["answer"],
                rewritten_question=cached_payload["rewritten_question"],
                sources=[SourceInfo(**s) for s in cached_payload["sources"]],
                session_id=body.session_id,
                model_used="cache",
                cached=True,
                processing_time_ms=0.0,
                security_notes=security_notes,
            )

        # ---- Step 3: Execute RAG Pipeline ----
        try:
            result = ask(cleaned_message, session_id=body.session_id)
        except Exception as e:
            logger.error(f"RAG Pipeline failed: {e}", extra={"extra_data": {
                "session_id": body.session_id,
                "error": str(e),
            }})
            metrics.record_request(latency_ms=0, error=True)
            raise HTTPException(
                status_code=500,
                detail="An error occurred while processing your query."
            )

        raw_answer = result["answer"]
        rewritten_q = result.get("rewritten_question", cleaned_message)
        formatted_sources = [
            {
                "content": doc.page_content,
                "source": doc.metadata.get("source", "Unknown")
            } for doc in result.get("sources", [])
        ]

        # ---- Step 4: Output Validation ----
        validated_answer, output_warnings = security.check_output(raw_answer)
        security_notes.extend(output_warnings)

        # ---- Step 5: Cache Store ----
        cache_payload = {
            "answer": validated_answer,
            "rewritten_question": rewritten_q,
            "sources": formatted_sources,
        }
        cache.set(cache_key, cache_payload)

    # ---- Step 6: Logging & Metrics ----
    input_tokens = int(len(cleaned_message.split()) * 1.3)
    output_tokens = int(len(validated_answer.split()) * 1.3)

    metrics.record_request(
        latency_ms=timer.elapsed_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_hit=False,
    )

    logger.info("Request completed", extra={"extra_data": {
        "session_id": body.session_id,
        "latency_ms": round(timer.elapsed_ms, 2),
        "security_notes": security_notes,
    }})

    return ChatResponse(
        answer=validated_answer,
        rewritten_question=rewritten_q,
        sources=[SourceInfo(**s) for s in formatted_sources],
        session_id=body.session_id,
        model_used=get_settings().primary_model,
        cached=False,
        processing_time_ms=round(timer.elapsed_ms, 2),
        security_notes=security_notes,
    )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check for Docker/monitoring."""
    settings = get_settings()
    checks = {
        "security": security is not None,
        "cache": cache is not None,
        "metrics": metrics is not None,
    }
    all_healthy = all(checks.values())
    return HealthResponse(
        status="healthy" if all_healthy else "degraded",
        environment=settings.app_env,
        checks=checks,
    )


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    """Metrics endpoint for monitoring."""
    return MetricsResponse(**metrics.summary)


@app.get("/cache/stats")
async def get_cache_stats():
    """Cache statistics."""
    return cache.stats