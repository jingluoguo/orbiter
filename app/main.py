from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from app.api.routes import admin, admin_llm, health, llm, push
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db.session import init_db
from app.services.scheduler import scheduler_service


configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    await scheduler_service.start()
    logger.info("service_started", extra={"app": settings.app_name, "version": settings.app_version})
    try:
        yield
    finally:
        await scheduler_service.shutdown()
        logger.info("service_stopped", extra={"app": settings.app_name})


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

register_exception_handlers(app)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    logger.info("request_started", extra={"method": request.method, "path": request.url.path})
    response = await call_next(request)
    logger.info(
        "request_finished",
        extra={"method": request.method, "path": request.url.path, "status_code": response.status_code},
    )
    return response

app.include_router(health.router, prefix=settings.api_prefix, tags=["health"])
app.include_router(admin.router, prefix=settings.api_prefix, tags=["admin"])
app.include_router(admin_llm.router, prefix=settings.api_prefix, tags=["admin-llm"])
app.include_router(push.router, prefix=settings.api_prefix, tags=["push"])
app.include_router(llm.router, prefix=settings.api_prefix, tags=["llm"])
