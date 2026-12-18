"""
FastAPI Application
Main entry point for the backend API
"""

import asyncio
import gc
import hashlib
import json
import logging
import secrets
import shutil
import sys
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, AsyncGenerator, Literal

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Path as FastAPIPath, Request, Response, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.auth import (
    AuthStore,
    GoogleProviderUnavailable,
    InvalidGoogleCredential,
    UserAlreadyExists,
    hash_password,
    normalize_display_name,
    normalize_email,
    verify_google_credential,
    verify_password,
)
from backend.chat_history import ChatHistoryStore
from backend.services.assistant_service import HybridAssistant
from backend.services.model_rate_limiter import (
    ModelRateLimiter,
    RateLimitRejected,
    RateLimitUnavailable,
    estimate_prompt_tokens,
)
from backend.config import settings
from backend.core.document_processing.dispatcher import DocumentDispatcher, FileType
from backend.utils.cache import QueryCache

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SESSION_COOKIE_NAME = "pka_session"
auth_store = AuthStore(settings.AUTH_DB_PATH)
chat_history_store = ChatHistoryStore(settings.AUTH_DB_PATH)
assistants: dict[str, HybridAssistant] = {}
dispatchers: dict[str, DocumentDispatcher] = {}
assistant_initialization_errors: dict[str, str] = {}
assistant_initializing: set[str] = set()
_assistant_initialization_locks: dict[str, threading.Lock] = {}
_assistant_initialization_locks_guard = threading.Lock()
_ASSISTANT_INITIALIZATION_ERROR = (
    "Assistant initialization failed. Check backend logs for details."
)
model_rate_limiter = ModelRateLimiter(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    password=settings.REDIS_PASSWORD,
    enabled=settings.REDIS_ENABLED,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    settings.ensure_directories()
    auth_store.initialize()
    chat_history_store.initialize()
    users = auth_store.list_users()
    initialization_task = asyncio.create_task(_initialize_existing_users(users))
    logger.info(f"{settings.APP_NAME} v{settings.VERSION} started")
    try:
        yield
    finally:
        initialization_task.cancel()
        try:
            await initialization_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def enforce_frontend_origin(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api"):
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != settings.FRONTEND_ORIGIN:
            return JSONResponse(status_code=403, content={"detail": "Origin not allowed."})
    return await call_next(request)


def _user_paths(user_id: str) -> tuple[Path, Path]:
    user_root = settings.USER_DATA_PATH / user_id
    knowledge_base = user_root / "knowledge_base"
    vector_db = user_root / "vector_db"
    knowledge_base.mkdir(parents=True, exist_ok=True)
    return knowledge_base, vector_db


def _configured_model_provider_keys() -> dict[str, str | None]:
    return {
        "cohere": settings.COHERE_API_KEY,
        "groq": settings.GROQ_API_KEY,
        "openai": settings.OPENAI_API_KEY,
    }


def _resolve_model_provider(provider: str = "auto") -> str:
    api_keys = _configured_model_provider_keys()
    if provider == "auto":
        for candidate in ("cohere", "groq", "openai"):
            if api_keys[candidate]:
                return candidate
        raise HTTPException(
            status_code=400,
            detail="No model API key is configured. Add a Cohere, Groq, or OpenAI key.",
        )

    if provider not in api_keys:
        raise HTTPException(status_code=422, detail="Unsupported model provider.")
    if not api_keys[provider]:
        provider_name = {"cohere": "Cohere", "groq": "Groq", "openai": "OpenAI"}[provider]
        raise HTTPException(
            status_code=400,
            detail=f"{provider_name} API key is not configured.",
        )
    return provider


def _model_providers_for_request(provider: str) -> list[str]:
    api_keys = _configured_model_provider_keys()
    if provider == "auto":
        providers = [
            name for name in ("cohere", "groq", "openai")
            if api_keys[name]
        ]
        if not providers:
            raise HTTPException(
                status_code=400,
                detail="No model API key is configured. Add a Cohere, Groq, or OpenAI key.",
            )
        return providers
    return [_resolve_model_provider(provider)]


def get_assistant(user: dict[str, str], model_provider: str = "auto") -> HybridAssistant:
    assistant = assistants.get(user["id"])
    if assistant is None:
        provider = _resolve_model_provider(model_provider)
        knowledge_base, vector_db = _user_paths(user["id"])
        assistant = HybridAssistant(
            llm_provider=provider,
            knowledge_base_path=knowledge_base,
            vector_db_path=vector_db,
            cache_namespace=user["id"],
        )
        assistants[user["id"]] = assistant
    return assistant


def initialize_user_assistant(user: dict[str, str]) -> bool:
    user_id = user["id"]
    with _assistant_initialization_locks_guard:
        lock = _assistant_initialization_locks.setdefault(user_id, threading.Lock())

    with lock:
        assistant = assistants.get(user_id)
        if assistant and assistant.is_initialized:
            assistant_initialization_errors.pop(user_id, None)
            return True

        assistant_initializing.add(user_id)
        try:
            assistant = get_assistant(user)
            if not assistant.is_initialized and not assistant.initialize(force_rebuild=False):
                raise RuntimeError("Assistant initialization returned false.")
            assistant_initialization_errors.pop(user_id, None)
            return True
        except Exception:
            assistant_initialization_errors[user_id] = _ASSISTANT_INITIALIZATION_ERROR
            logger.exception("Assistant initialization failed for user %s", user_id)
            return False
        finally:
            assistant_initializing.discard(user_id)


async def _initialize_existing_users(users: list[dict[str, str]]) -> None:
    for user in users:
        await asyncio.to_thread(initialize_user_assistant, user)


def get_dispatcher(user: dict[str, str]) -> DocumentDispatcher:
    dispatcher = dispatchers.get(user["id"])
    if dispatcher is None:
        knowledge_base, _ = _user_paths(user["id"])
        dispatcher = DocumentDispatcher(str(knowledge_base))
        dispatchers[user["id"]] = dispatcher
    return dispatcher


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _create_session(response: Response, user: dict[str, str]) -> None:
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(
        seconds=settings.AUTH_SESSION_TTL_SECONDS
    )
    auth_store.create_session(user["id"], _token_hash(token), expires_at.isoformat())
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.AUTH_SESSION_TTL_SECONDS,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite="lax",
        path="/",
    )


def get_current_user(request: Request) -> dict[str, str]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    user = auth_store.get_user_for_session(_token_hash(token)) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return user


class SignupRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    password_confirm: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=1, max_length=8192)


class ChatMessage(BaseModel):
    message: str
    use_guardrails: bool = True
    provider: Literal["auto", "cohere", "groq", "openai"] = "auto"
    source_mode: Literal["auto", "documents", "general"] = "auto"


class QueryExpansionRequest(BaseModel):
    query: str


class ChatResponse(BaseModel):
    answer: str
    source_type: str
    sources: list
    message: str | None = None
    guardrails_enabled: bool = False
    provider: Literal["cohere", "groq", "openai"] | None = None
    source_mode: Literal["auto", "documents", "general"] = "auto"


class StoredChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=100_000)
    source_type: str | None = None
    timestamp: datetime | None = None
    message: str | None = None
    guardrails_enabled: bool | None = None
    provider: Literal["cohere", "groq", "openai"] | None = None
    source_mode: Literal["auto", "documents", "general"] | None = None
    sources: list[dict[str, Any]] | None = None


class SaveChatSessionRequest(BaseModel):
    messages: list[StoredChatMessage]


class UpdateAccountRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(max_length=254)


class DeleteAccountRequest(BaseModel):
    confirmation_email: str = Field(min_length=1, max_length=254)


@app.get("/api/auth/config")
async def get_auth_config():
    return {"google_client_id": settings.GOOGLE_CLIENT_ID}


@app.get("/api/auth/me")
async def get_current_user_info(user: dict[str, str] = Depends(get_current_user)):
    return {"user": user}


@app.put("/api/account")
async def update_account(
    payload: UpdateAccountRequest,
    user: dict[str, str] = Depends(get_current_user),
):
    try:
        email = normalize_email(payload.email)
        name = normalize_display_name(payload.name)
        updated_user = auth_store.update_user(user["id"], email, name)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except UserAlreadyExists as error:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        ) from error
    if updated_user is None:
        raise HTTPException(status_code=404, detail="Account not found.")
    return {"user": updated_user}


def _clear_user_cache(user_id: str) -> None:
    if not settings.REDIS_ENABLED:
        return

    assistant = assistants.get(user_id)
    cache = assistant.cache if assistant else QueryCache(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=settings.REDIS_DB,
        password=settings.REDIS_PASSWORD,
        ttl=settings.CACHE_TTL,
        enabled=True,
        namespace=user_id,
    )
    try:
        if not cache.enabled:
            logger.warning("Cache unavailable while deleting account data for user %s", user_id)
        elif not cache.clear_all():
            logger.warning("Could not clear cached account data for user %s", user_id)
    finally:
        if assistant is None:
            cache.close()


@app.delete("/api/account")
async def delete_account(
    payload: DeleteAccountRequest,
    response: Response,
    user: dict[str, str] = Depends(get_current_user),
):
    try:
        confirmation_email = normalize_email(payload.confirmation_email)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if confirmation_email != user["email"]:
        raise HTTPException(status_code=400, detail="The confirmation email does not match.")

    _clear_user_cache(user["id"])
    assistant = assistants.pop(user["id"], None)
    if assistant:
        assistant.cache.close()
        assistant.vector_store.delete_collection()
        assistant.rag_chain = None
        assistant.general_chain = None
        assistant.retriever = None
        del assistant
        gc.collect()

    data_root = settings.USER_DATA_PATH.resolve()
    user_data_path = (data_root / user["id"]).resolve()
    if user_data_path.parent != data_root:
        raise HTTPException(status_code=500, detail="Account data path is invalid.")
    try:
        if user_data_path.exists():
            shutil.rmtree(user_data_path)
    except OSError as error:
        logger.exception("Could not remove account data for user %s", user["id"])
        raise HTTPException(
            status_code=500,
            detail="Could not remove account data. The account was not deleted.",
        ) from error

    if not auth_store.delete_user(user["id"]):
        raise HTTPException(status_code=404, detail="Account not found.")
    dispatchers.pop(user["id"], None)
    assistant_initialization_errors.pop(user["id"], None)
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return {"status": "deleted"}


@app.post("/api/auth/signup")
async def signup(
    payload: SignupRequest,
    response: Response,
    background_tasks: BackgroundTasks,
):
    if payload.password != payload.password_confirm:
        raise HTTPException(status_code=422, detail="Passwords do not match.")
    try:
        email = normalize_email(payload.email)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    try:
        user = auth_store.create_user(email, password_hash=hash_password(payload.password))
    except UserAlreadyExists as error:
        raise HTTPException(status_code=409, detail="An account with this email already exists.") from error
    _create_session(response, user)
    background_tasks.add_task(initialize_user_assistant, user)
    return {"user": user}


@app.post("/api/auth/login")
async def login(
    payload: LoginRequest,
    response: Response,
    background_tasks: BackgroundTasks,
):
    try:
        email = normalize_email(payload.email)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    account = auth_store.get_user_by_email(email)
    if account is None or not verify_password(payload.password, account["password_hash"]):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    user = {
        "id": account["id"],
        "email": account["email"],
        "name": account["display_name"],
    }
    _create_session(response, user)
    background_tasks.add_task(initialize_user_assistant, user)
    return {"user": user}


@app.post("/api/auth/google")
async def google_login(
    payload: GoogleLoginRequest,
    response: Response,
    background_tasks: BackgroundTasks,
):
    try:
        email, subject = verify_google_credential(payload.credential, settings.GOOGLE_CLIENT_ID)
    except InvalidGoogleCredential as error:
        raise HTTPException(status_code=401, detail="Google credential is invalid or expired.") from error
    except GoogleProviderUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    user = auth_store.get_user_by_google_subject(subject)
    if user is None:
        if auth_store.get_user_by_email(email) is not None:
            raise HTTPException(
                status_code=409,
                detail="This email already has a password account. Sign in with email and password.",
            )
        try:
            user = auth_store.create_user(email, google_subject=subject)
        except UserAlreadyExists as error:
            raise HTTPException(status_code=409, detail="This account is already registered.") from error
    _create_session(response, user)
    background_tasks.add_task(initialize_user_assistant, user)
    return {"user": user}


@app.post("/api/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if token:
        auth_store.delete_session(_token_hash(token))
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=settings.AUTH_COOKIE_SECURE,
        samesite="lax",
        path="/",
    )
    return {"status": "logged_out"}


@app.get("/api/status")
async def get_status(user: dict[str, str] = Depends(get_current_user)):
    """Get backend status"""
    assistant = assistants.get(user["id"])
    knowledge_base, _ = _user_paths(user["id"])
    pdf_count = len(list(knowledge_base.rglob("*.pdf")))
    
    stats = {
        "documents": 0,
        "pdfs": pdf_count
    }
    
    if assistant and assistant.is_initialized:
        assistant_stats = assistant.get_stats()
        stats["documents"] = assistant_stats['vector_store'].get('document_count', 0)
    
    return {
        "initialized": assistant is not None and assistant.is_initialized,
        "initializing": user["id"] in assistant_initializing,
        "initialization_error": assistant_initialization_errors.get(user["id"]),
        "provider": assistant.llm_provider if assistant else "auto",
        "stats": stats
    }


@app.get("/api/models/status")
async def get_models_status(user: dict[str, str] = Depends(get_current_user)):
    try:
        configured = {
            provider
            for provider, api_key in _configured_model_provider_keys().items()
            if api_key
        }
        return model_rate_limiter.get_status(user["id"], configured)
    except RateLimitUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/api/initialize")
async def initialize(user: dict[str, str] = Depends(get_current_user)):
    """Initialize the assistant"""
    if not await asyncio.to_thread(initialize_user_assistant, user):
        raise HTTPException(status_code=503, detail=_ASSISTANT_INITIALIZATION_ERROR)

    assistant = assistants[user["id"]]
    stats = assistant.get_stats()
    knowledge_base, _ = _user_paths(user["id"])
    pdf_count = len(list(knowledge_base.rglob("*.pdf")))
    
    return {
        "status": "initialized",
        "stats": {
            "documents": stats['vector_store'].get('document_count', 0),
            "pdfs": pdf_count
        }
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(message: ChatMessage, user: dict[str, str] = Depends(get_current_user)):
    """Chat with the assistant"""
    assistant = assistants.get(user["id"])
    
    if not assistant or not assistant.is_initialized:
        if user["id"] in assistant_initializing:
            raise HTTPException(status_code=503, detail="Assistant is still initializing.")
        if user["id"] in assistant_initialization_errors:
            raise HTTPException(
                status_code=503,
                detail=assistant_initialization_errors[user["id"]],
            )
        raise HTTPException(status_code=400, detail="Assistant not initialized")

    providers = _model_providers_for_request(message.provider)
    estimated_tokens = estimate_prompt_tokens(message.message)
    rejected: list[RateLimitRejected] = []

    for provider in providers:
        cache_key = f"{provider}:{message.source_mode}:{message.message}"
        cached_response = assistant.cache.get(cache_key)
        if cached_response:
            result = dict(cached_response)
            result.pop("_no_llm_usage", None)
            if message.use_guardrails:
                if result.get("source_type") == "knowledge_base":
                    result["message"] = "Answered from your knowledge base."
                elif result.get("source_type") == "general_knowledge":
                    result["message"] = "Answered using general knowledge."
            result["guardrails_enabled"] = message.use_guardrails
            result["provider"] = provider
            result["source_mode"] = message.source_mode
            return ChatResponse(**result)

        try:
            reservation = model_rate_limiter.authorize(
                user["id"],
                provider,
                estimated_tokens,
            )
        except RateLimitRejected as error:
            if message.provider != "auto":
                headers = (
                    {"Retry-After": str(error.retry_after)}
                    if error.retry_after is not None
                    else None
                )
                raise HTTPException(
                    status_code=error.status_code,
                    detail=error.detail,
                    headers=headers,
                ) from error
            rejected.append(error)
            continue
        except RateLimitUnavailable as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        try:
            result = dict(
                assistant.ask(
                    message.message,
                    model_provider=provider,
                    source_mode=message.source_mode,
                )
            )
        except Exception as error:
            try:
                model_rate_limiter.refund(reservation)
            except RateLimitUnavailable as refund_error:
                raise HTTPException(status_code=503, detail=str(refund_error)) from error

            logger.exception("Chat failed with provider %s", provider)
            upstream_status = getattr(error, "status_code", None)
            if upstream_status == 429:
                try:
                    retry_after = model_rate_limiter.block_provider_for_minute(provider)
                except RateLimitUnavailable as block_error:
                    raise HTTPException(status_code=503, detail=str(block_error)) from error
                rate_error = RateLimitRejected(
                    429,
                    f"{provider.title()} is temporarily rate-limited.",
                    retry_after,
                )
                if message.provider == "auto":
                    rejected.append(rate_error)
                    continue
                raise HTTPException(
                    status_code=429,
                    detail=rate_error.detail,
                    headers={"Retry-After": str(retry_after)},
                ) from error
            raise HTTPException(
                status_code=502,
                detail=f"{provider.title()} could not complete the request.",
            ) from error

        if result.get("source_type") == "error":
            try:
                model_rate_limiter.refund(reservation)
            except RateLimitUnavailable as error:
                raise HTTPException(status_code=503, detail=str(error)) from error

            upstream_status = result.get("provider_status_code")
            if upstream_status == 429:
                try:
                    retry_after = model_rate_limiter.block_provider_for_minute(provider)
                except RateLimitUnavailable as error:
                    raise HTTPException(status_code=503, detail=str(error)) from error
                rate_error = RateLimitRejected(
                    429,
                    f"{provider.title()} is temporarily rate-limited.",
                    retry_after,
                )
                if message.provider == "auto":
                    rejected.append(rate_error)
                    continue
                raise HTTPException(
                    status_code=429,
                    detail=rate_error.detail,
                    headers={"Retry-After": str(retry_after)},
                )
            raise HTTPException(
                status_code=502,
                detail=f"{provider.title()} could not complete the request.",
            )

        if result.pop("_no_llm_usage", False):
            try:
                model_rate_limiter.refund(reservation)
            except RateLimitUnavailable as error:
                raise HTTPException(status_code=503, detail=str(error)) from error

        if message.use_guardrails:
            if result.get("source_type") == "knowledge_base":
                result["message"] = "Answered from your knowledge base."
            elif result.get("source_type") == "general_knowledge":
                result["message"] = "Answered using general knowledge."
        result["guardrails_enabled"] = message.use_guardrails
        result["provider"] = provider
        result["source_mode"] = message.source_mode
        return ChatResponse(**result)

    if rejected:
        statuses = {error.status_code for error in rejected}
        status_code = (
            413 if statuses == {413}
            else 429 if 429 in statuses
            else 503
        )
        retry_after_values = [
            error.retry_after for error in rejected
            if error.retry_after is not None
        ]
        headers = (
            {"Retry-After": str(min(retry_after_values))}
            if retry_after_values
            else None
        )
        raise HTTPException(
            status_code=status_code,
            detail=f"No model is currently available. {rejected[0].detail}",
            headers=headers,
        )

    raise HTTPException(status_code=503, detail="No model is currently available.")


@app.get("/api/chat/sessions")
async def list_chat_sessions(user: dict[str, str] = Depends(get_current_user)):
    return chat_history_store.list_sessions(user["id"])


@app.get("/api/chat/sessions/{session_id}")
async def get_chat_session(
    session_id: str = FastAPIPath(..., min_length=1, max_length=100),
    user: dict[str, str] = Depends(get_current_user),
):
    session = chat_history_store.get_session(user["id"], session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return session


@app.put("/api/chat/sessions/{session_id}")
async def save_chat_session(
    payload: SaveChatSessionRequest,
    session_id: str = FastAPIPath(..., min_length=1, max_length=100),
    user: dict[str, str] = Depends(get_current_user),
):
    if not payload.messages or len(payload.messages) > 500:
        raise HTTPException(status_code=422, detail="A chat must contain between 1 and 500 messages.")

    messages = [json.loads(message.json()) for message in payload.messages]
    serialized_size = len(json.dumps(messages, ensure_ascii=False).encode("utf-8"))
    if serialized_size > 5_000_000:
        raise HTTPException(status_code=413, detail="Chat history is too large to save.")

    return chat_history_store.save_session(user["id"], session_id, messages)


@app.delete("/api/chat/sessions/{session_id}")
async def delete_chat_session(
    session_id: str = FastAPIPath(..., min_length=1, max_length=100),
    user: dict[str, str] = Depends(get_current_user),
):
    if not chat_history_store.delete_session(user["id"], session_id):
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return {"status": "deleted"}


@app.post("/api/clear")
async def clear_history(user: dict[str, str] = Depends(get_current_user)):
    """Clear chat history"""
    assistant = assistants.get(user["id"])
    if assistant:
        assistant.clear_memory()
        return {"status": "cleared"}
    
    return {"status": "no_assistant"}


@app.post("/api/expand-query", dependencies=[Depends(get_current_user)])
async def expand_query(
    request: QueryExpansionRequest,
):
    """Expand query with synonyms and related terms"""
    query = request.query.strip()
    
    # Don't expand very short queries
    if len(query) < 3:
        return {"expansions": []}
    
    try:
        from backend.core.llm.factory import LLMFactory
        
        # Use a fast, lightweight LLM call for query expansion
        llm = LLMFactory.create(temperature=0.7)
        
        expansion_prompt = f"""Given the search query: "{query}"

Generate 3-5 related search terms, synonyms, or query expansions that would help find better information.
Return ONLY a comma-separated list of terms, nothing else.

Examples:
Query: "machine learning" -> deep learning, AI algorithms, neural networks, ML models
Query: "climate change" -> global warming, environmental impact, carbon emissions
Query: "python programming" -> python coding, python development, python scripts

Query: "{query}" ->"""
        
        response = llm.invoke(expansion_prompt)
        
        # Parse the response
        if hasattr(response, 'content'):
            expansions_text = response.content.strip()
        else:
            expansions_text = str(response).strip()
        
        # Split by comma and clean up
        expansions = [term.strip() for term in expansions_text.split(',') if term.strip()]
        
        # Limit to 5 suggestions and remove duplicates
        expansions = list(dict.fromkeys(expansions))[:5]
        
        # Filter out the original query
        expansions = [exp for exp in expansions if exp.lower() != query.lower()]
        
        return {"expansions": expansions}
        
    except Exception as e:
        logger.error(f"Query expansion error: {e}")
        # Return empty list on error
        return {"expansions": []}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "running"
    }


@app.get("/api/file-types", dependencies=[Depends(get_current_user)])
async def get_file_types():
    """Get supported file types and their allowed extensions"""
    return {
        "types": [
            {
                "id": "pdf",
                "name": "PDF",
                "extensions": [".pdf"],
                "icon": "📄"
            },
            {
                "id": "docx",
                "name": "DOCX",
                "extensions": [".docx", ".doc"],
                "icon": "📝"
            },
            {
                "id": "txt",
                "name": "TXT",
                "extensions": [".txt"],
                "icon": "📃"
            },
            {
                "id": "md",
                "name": "Markdown",
                "extensions": [".md", ".markdown"],
                "icon": "📋"
            },
            {
                "id": "image",
                "name": "Image",
                "extensions": [".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".gif"],
                "icon": "🖼️"
            }
        ]
    }


@app.post("/api/upload")
async def upload_file(
    file: UploadFile = File(...),
    file_type: str = Form(...),
    user: dict[str, str] = Depends(get_current_user),
):
    """
    Upload and process a file
    Saves to structured knowledge_base/ directory by type
    
    Args:
        file: The uploaded file
        file_type: Type of file (pdf, docx, txt, md, image)
    """
    try:
        # Validate file type
        try:
            selected_type = FileType(file_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid file type: {file_type}")
        
        # Get dispatcher
        disp = get_dispatcher(user)
        
        # Validate file extension
        safe_filename = Path((file.filename or "").replace("\\", "/")).name
        if not safe_filename:
            raise HTTPException(status_code=400, detail="A filename is required.")
        file_extension = Path(safe_filename).suffix.lower()
        allowed_extensions = disp.get_allowed_extensions(selected_type)
        
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file extension {file_extension} for type {file_type}. "
                       f"Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Save file to appropriate directory (structured by type)
        storage_path = disp.get_storage_path(selected_type)
        file_path = storage_path / safe_filename
        
        # Check if file already exists
        if file_path.exists():
            raise HTTPException(
                status_code=409,
                detail=f"File {safe_filename} already exists"
            )
        
        # Save uploaded file
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"Saved file to structured directory: {file_path}")
        
        # Process through pipeline
        result = disp.process_pipeline(str(file_path))
        
        if not result["success"]:
            # Clean up file if processing failed
            file_path.unlink()
            raise HTTPException(status_code=500, detail=result.get("error", "Processing failed"))
        
        # Get documents from result
        documents = result.get("documents", [])
        
        # If assistant is initialized, add documents to vector store
        assistant = assistants.get(user["id"])
        if assistant and assistant.is_initialized:
            if documents:
                # Add to vector store
                assistant.vector_store.add_documents(documents)
                logger.info(f"Added {len(documents)} chunks to vector store")
        
        return {
            "status": "success",
            "filename": safe_filename,
            "file_type": file_type,
            "storage_path": str(storage_path),
            "chunks": result["chunks"],
            "total_chars": result["total_chars"],
            "extraction_method": documents[0].metadata.get("extraction_method") if documents else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
