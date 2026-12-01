import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.pipeline import pipeline
from app.request_limits import InferenceBodyLimitMiddleware
from app.routers import vision, nlp, chatbot, dashboard
from app.models.schemas import HealthResponse

# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler initializing DB and shared ML Pipeline."""
    logger.info("Initializing Smart Retail Application Startup...")
    init_db()
    pipeline.initialize()
    logger.info("Application Startup Completed!")
    yield
    logger.info("Shutting down application...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Experimental retail inference demos and restricted operator analytics.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(InferenceBodyLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# Register Routers
app.include_router(vision.router)
app.include_router(nlp.router)
app.include_router(chatbot.router)
app.include_router(dashboard.router)


@app.get("/", summary="Root API Welcome Endpoint")
def root():
    return {
        "title": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "Online",
        "docs": "/docs",
    }


@app.get("/health", response_model=HealthResponse, summary="Health Check Endpoint")
def health_check():
    components = pipeline.component_status()
    models_loaded = all(components.values())
    return HealthResponse(
        status="Healthy" if models_loaded else "Degraded",
        version=settings.VERSION,
        models_loaded=models_loaded,
        components=components,
        environment=settings.ENVIRONMENT,
    )
