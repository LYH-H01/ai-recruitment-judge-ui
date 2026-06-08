import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.router import api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.db.base import engine, Base
from app.models import *  # noqa: F401,F403 — register all models

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    # Auto-create tables in dev mode
    if settings.app_env == "development":
        logger.info("Development mode: creating tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("Tables ready.")
    yield


app = FastAPI(
    title="AI招聘审美官档案系统",
    description="候选人筛选、面试评价、档案管理后端服务",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "ai-recruitment-judge"}
