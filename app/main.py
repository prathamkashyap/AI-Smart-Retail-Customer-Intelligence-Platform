from __future__ import annotations

from contextlib import asynccontextmanager
import logging
import re
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import schema_revision
from app.errors import ApiError, api_error_handler, http_error_handler, unhandled_error_handler, validation_error_handler
from app.inference import inference_executor
from app.models.schemas import HealthResponse, ReadinessResponse
from app.observability import request_id_context
from app.pipeline import pipeline
from app.request_limits import InferenceBodyLimitMiddleware
from app.routers import chatbot, customers, dashboard, nlp, retail_analytics, vision

logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("smart_retail")
REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
HEAD_REVISION = "20261206_02"


@asynccontextmanager
async def lifespan(app: FastAPI):
    pipeline.initialize()
    revision = schema_revision()
    if revision != HEAD_REVISION:
        logger.warning("Database schema is not at the expected revision. revision=%s", revision)
    try:
        yield
    finally:
        pending = await inference_executor.shutdown()
        if pending:
            logger.warning("Inference workers still running at shutdown. pending=%s", pending)


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Versioned public retail demos and restricted operator analytics.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)
app.add_exception_handler(ApiError, api_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(Exception, unhandled_error_handler)
app.add_exception_handler(HTTPException, http_error_handler)
app.add_middleware(InferenceBodyLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key", "Idempotency-Key", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    supplied = request.headers.get("X-Request-ID")
    request_id = supplied if supplied and REQUEST_ID.fullmatch(supplied) else uuid4().hex
    token = request_id_context.set(request_id)
    try:
        response = await call_next(request)
    finally:
        request_id_context.reset(token)
    response.headers["X-Request-ID"] = request_id
    return response


for router in (vision.router, nlp.router, chatbot.router, customers.router, dashboard.router, retail_analytics.router):
    app.include_router(router, prefix="/api/v1")
    app.include_router(router, include_in_schema=False)


@app.get("/", summary="Root API Welcome Endpoint")
def root() -> dict[str, str]:
    return {"title": settings.PROJECT_NAME, "version": settings.VERSION, "status": "Online", "docs": "/docs"}


@app.get("/live", summary="Process liveness")
@app.get("/api/v1/live", include_in_schema=False)
def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health", response_model=HealthResponse, summary="Model and schema health")
@app.get("/api/v1/health", response_model=HealthResponse, include_in_schema=False)
def health_check() -> HealthResponse:
    components = pipeline.component_status()
    revision = schema_revision()
    is_ready = all(components.values()) and revision == HEAD_REVISION
    return HealthResponse(
        status="Healthy" if is_ready else "Degraded",
        version=settings.VERSION,
        models_loaded=all(components.values()),
        components=components,
        schema_revision=revision,
        artifacts=pipeline.artifact_metadata(),
        environment=settings.ENVIRONMENT,
    )


@app.get("/ready", response_model=ReadinessResponse, summary="Deployment readiness")
def readiness() -> ReadinessResponse:
    components = pipeline.component_status()
    revision = schema_revision()
    return ReadinessResponse(ready=all(components.values()) and revision == HEAD_REVISION, schema_revision=revision, components=components)
