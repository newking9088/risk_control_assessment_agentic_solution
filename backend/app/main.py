import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.audit import AuditMiddleware
from app.config.settings import get_settings
from app.errors import (
    AppError,
    MissingStepError,
    app_error_handler,
    generic_error_handler,
    missing_step_handler,
)
from app.infra.db import close_db_pool, init_db_pool
from app.infra.redis_client import close_redis, init_redis
from app.limits import limit_requests
from app.middleware.permissions import require_minimum_role
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routes import (
    admin,
    approvals,
    assessments,
    chat,
    collaborators,
    controls,
    controls_catalog,
    documents,
    health,
    notifications,
    preparation,
    questionnaire,
    report,
    risks,
    taxonomy_management,
)
from app.routes import settings as settings_route
from app.routes.risks import agent_router

settings = get_settings()
logging.basicConfig(level=settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db_pool()
    await init_redis()
    yield
    await close_db_pool()
    await close_redis()


app = FastAPI(
    title="RCA Platform API",
    version="0.1.0",
    docs_url="/api/docs" if settings.enable_docs else None,
    openapi_url="/api/openapi.json" if settings.enable_docs else None,
    redoc_url=None,
    lifespan=lifespan,
    dependencies=[Depends(limit_requests)],
)

# ── Middleware (last-added runs first) ────────────────────────
app.add_middleware(AuditMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Error handlers ────────────────────────────────────────────
app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
app.add_exception_handler(MissingStepError, missing_step_handler)  # type: ignore[arg-type]
app.add_exception_handler(Exception, generic_error_handler)

# ── Routers ───────────────────────────────────────────────────
app.include_router(health.router, prefix="/api")

viewer_dep = Depends(require_minimum_role("viewer"))
analyst_dep = Depends(require_minimum_role("analyst"))
lead_dep = Depends(require_minimum_role("delivery_lead"))
admin_dep = Depends(require_minimum_role("admin"))

app.include_router(assessments.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(report.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(documents.router, prefix="/api", dependencies=[analyst_dep])
app.include_router(risks.router, prefix="/api", dependencies=[analyst_dep])
app.include_router(controls.router, prefix="/api", dependencies=[analyst_dep])
app.include_router(approvals.router, prefix="/api", dependencies=[analyst_dep])
app.include_router(chat.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(admin.router, prefix="/api", dependencies=[admin_dep])
app.include_router(settings_route.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(controls_catalog.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(taxonomy_management.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(collaborators.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(notifications.router, prefix="/api", dependencies=[viewer_dep])
app.include_router(preparation.router, prefix="/api", dependencies=[analyst_dep])
app.include_router(questionnaire.router, prefix="/api", dependencies=[analyst_dep])
app.include_router(agent_router, prefix="/api", dependencies=[analyst_dep])

# ── Prometheus metrics (optional) ─────────────────────────────
if settings.enable_metrics:
    from prometheus_fastapi_instrumentator import Instrumentator

    Instrumentator().instrument(app).expose(app)
