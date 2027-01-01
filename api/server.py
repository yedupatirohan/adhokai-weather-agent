import asyncio
import logging
import os
import time
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from main import ask_assistant
from api.schemas import ChatRequest, ChatResponse, HealthResponse

from database.conversation_store import (
    init_db,
    load_history,
    save_history,
    delete_session,
    list_conversations,
    get_conversation,
)


# Configure application logging.
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format=(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    ),
)

logger = logging.getLogger(__name__)


# Configure rate limiting.
CHAT_RATE_LIMIT = os.getenv("CHAT_RATE_LIMIT", "10/minute")

limiter = Limiter(key_func=get_remote_address)


# Initialize FastAPI application.
app = FastAPI(
    title="AI Weather Assistant API",
    description=(
        "A conversational weather assistant powered by Gemini "
        "and real-time weather data."
    ),
    version="1.0.0",
)


# Configure CORS for the React frontend.
FRONTEND_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]

# Add the deployed Vercel frontend URL when configured.
FRONTEND_URL = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
if FRONTEND_URL:
    FRONTEND_ORIGINS.append(FRONTEND_URL)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


# Register rate limiting with FastAPI.
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)


# Maintain a separate lock for each conversation session.
SESSION_LOCKS: dict[str, asyncio.Lock] = {}


def get_session_lock(session_id: str) -> asyncio.Lock:
    if session_id not in SESSION_LOCKS:
        SESSION_LOCKS[session_id] = asyncio.Lock()

    return SESSION_LOCKS[session_id]


# Initialize the configured conversation database.
init_db()


# Monitor incoming HTTP requests.
@app.middleware("http")
async def monitor_requests(request: Request, call_next):

    request_id = str(uuid4())
    request.state.request_id = request_id

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        duration_ms = (time.perf_counter() - start_time) * 1000

        response.headers["X-Request-ID"] = request_id

        logger.info(
            "HTTP request completed | "
            "method=%s path=%s status_code=%s "
            "duration_ms=%.2f request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request_id,
        )

        return response

    except Exception:
        duration_ms = (time.perf_counter() - start_time) * 1000

        logger.exception(
            "HTTP request failed | "
            "method=%s path=%s duration_ms=%.2f request_id=%s",
            request.method,
            request.url.path,
            duration_ms,
            request_id,
        )

        raise


@app.get("/", response_model=HealthResponse)
def home():
    return HealthResponse(
        status="success",
        message="AI Weather Assistant API is running.",
    )


@app.get("/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(
        status="healthy",
        message="The API is operational.",
    )


# Retrieve recent conversations.
@app.get("/conversations")
def get_recent_conversations(limit: int = 20):

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=422,
            detail="Limit must be between 1 and 100.",
        )

    try:
        conversations = list_conversations(limit=limit)

        return {
            "conversations": conversations,
            "count": len(conversations),
        }

    except Exception:
        logger.exception("Failed to retrieve conversations.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve conversations.",
        )


# Retrieve a conversation and its messages.
@app.get("/conversations/{session_id}")
def get_conversation_details(session_id: str):

    try:
        conversation = get_conversation(session_id)

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        return conversation

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Failed to retrieve conversation | session_id=%s",
            session_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve conversation details.",
        )


@app.post("/chat", response_model=ChatResponse)
@limiter.limit(CHAT_RATE_LIMIT)
async def chat(request: Request, chat_request: ChatRequest):

    question = chat_request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty or contain only spaces.",
        )

    session_id = chat_request.session_id or str(uuid4())
    session_lock = get_session_lock(session_id)

    request_id = request.state.request_id
    start_time = time.perf_counter()

    try:
        async with session_lock:

            if chat_request.session_id is None:
                history = []

            else:
                history = load_history(session_id)

                if history is None:
                    raise HTTPException(
                        status_code=404,
                        detail=(
                            "Conversation session not found. "
                            "Start a new session."
                        ),
                    )

            answer = await ask_assistant(question, history)

            save_history(session_id, history)

            duration_ms = (time.perf_counter() - start_time) * 1000

            logger.info(
                "Chat request processed successfully | "
                "session_id=%s duration_ms=%.2f request_id=%s",
                session_id,
                duration_ms,
                request_id,
            )

            return ChatResponse(
                session_id=session_id,
                answer=answer,
            )

    except HTTPException:
        raise

    except Exception:
        duration_ms = (time.perf_counter() - start_time) * 1000

        logger.exception(
            "Chat processing failed | "
            "session_id=%s duration_ms=%.2f request_id=%s",
            session_id,
            duration_ms,
            request_id,
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "The assistant could not process your request. "
                "Please try again."
            ),
        )


@app.delete("/sessions/{session_id}", response_model=HealthResponse)
async def reset_session(session_id: str, request: Request):

    session_lock = get_session_lock(session_id)

    request_id = request.state.request_id

    try:
        async with session_lock:

            deleted = delete_session(session_id)

            if not deleted:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation session not found.",
                )

            logger.info(
                "Conversation session cleared | "
                "session_id=%s request_id=%s",
                session_id,
                request_id,
            )

            return HealthResponse(
                status="success",
                message="Conversation session cleared.",
            )

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Failed to clear conversation session | "
            "session_id=%s request_id=%s",
            session_id,
            request_id,
        )

        raise HTTPException(
            status_code=500,
            detail="The conversation session could not be cleared.",
        )
