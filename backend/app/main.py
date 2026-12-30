import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.database import close_mongo_connection, connect_to_mongo
from app.routers import (
    admin,
    analytics,
    applications,
    auth,
    career,
    chatbot,
    cover_letters,
    interviews,
    jobs,
    notifications,
    profile,
    recommendations,
    resumes,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.RATE_LIMIT_PER_MINUTE}/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await connect_to_mongo()
    except Exception as exc:
        logger.warning("MongoDB connection failed during startup (check MONGODB_URI): %s", exc)
    yield
    await close_mongo_connection()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Powered Job Recommendation and Resume Analyzer with Real-Time Job Updates and Online Job Applications.",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    origin = request.headers.get("origin", "")
    headers = {}
    if origin and (origin in settings.cors_origins or "*" in settings.cors_origins):
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=500,
        content={"detail": f"Server error: {type(exc).__name__}. Check Render Logs and MONGODB_URI."},
        headers=headers,
    )

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(profile.router, prefix=API_PREFIX)
app.include_router(resumes.router, prefix=API_PREFIX)
app.include_router(jobs.router, prefix=API_PREFIX)
app.include_router(applications.router, prefix=API_PREFIX)
app.include_router(recommendations.router, prefix=API_PREFIX)
app.include_router(career.router, prefix=API_PREFIX)
app.include_router(chatbot.router, prefix=API_PREFIX)
app.include_router(interviews.router, prefix=API_PREFIX)
app.include_router(cover_letters.router, prefix=API_PREFIX)
app.include_router(analytics.router, prefix=API_PREFIX)
app.include_router(notifications.router, prefix=API_PREFIX)
app.include_router(admin.router, prefix=API_PREFIX)


@app.api_route("/", methods=["GET", "HEAD"])
async def root():
    return {
        "name": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "api_prefix": API_PREFIX,
    }


@app.api_route("/health", methods=["GET", "HEAD"])
async def health():
    from app.database import db_manager

    return {
        "status": "ok",
        "database_initialized": db_manager.db is not None,
    }


@app.get("/health/db")
async def health_db():
    from app.database import db_manager

    if db_manager.db is None:
        return {"database_connected": False, "database_error": "db client not initialized"}
    try:
        await db_manager.db.command("ping")
        return {"database_connected": True, "database_error": None}
    except Exception as exc:
        return {"database_connected": False, "database_error": f"{type(exc).__name__}: {str(exc)[:250]}"}
