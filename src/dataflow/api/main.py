"""DataFlow API composition root."""

import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from dataflow.application.audit import request_id as audit_request_id
from dataflow.infrastructure.logging import configure_logging
from dataflow.infrastructure.readiness import database_ready
from dataflow.infrastructure.settings import get_settings
from dataflow.presentation.audit import router as audit_router
from dataflow.presentation.auth import router as auth_router
from dataflow.presentation.engineering import router as engineering_router
from dataflow.presentation.errors import error_response, install_error_handlers
from dataflow.presentation.pipelines import router as pipelines_router
from dataflow.presentation.runs import router as runs_router
from dataflow.presentation.sources import router as sources_router
from dataflow.presentation.users import router as users_router
from dataflow.presentation.workspaces import router as workspaces_router

configure_logging(get_settings().log_level)
logger = logging.getLogger("dataflow.http")
app = FastAPI(title="DataFlow API", version="0.2.0")
install_error_handlers(app)
app.include_router(auth_router)
app.include_router(engineering_router)
app.include_router(audit_router)
app.include_router(users_router)
app.include_router(sources_router)
app.include_router(pipelines_router)
app.include_router(runs_router)
app.include_router(workspaces_router)


@app.middleware("http")
async def request_context(request: Request, call_next: object) -> Response:
    from collections.abc import Awaitable, Callable
    from typing import cast

    next_handler = cast(Callable[[Request], Awaitable[Response]], call_next)
    supplied = request.headers.get("X-Request-ID", "")
    valid = (
        0 < len(supplied) <= 64
        and supplied.isascii()
        and all(char.isalnum() or char in "-_." for char in supplied)
    )
    request.state.request_id = supplied if valid else str(uuid4())
    start = time.perf_counter()
    token = audit_request_id.set(request.state.request_id)
    try:
        response = await next_handler(request)
    except Exception as exc:
        logger.error("request failed", extra={"error_type": type(exc).__name__})
        response = error_response(request, 500, "internal_error", "An unexpected error occurred")
    finally:
        audit_request_id.reset(token)
    response.headers["X-Request-ID"] = request.state.request_id
    logger.info(
        "http request",
        extra={
            "request_id": request.state.request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": round((time.perf_counter() - start) * 1000, 2),
        },
    )
    return response


@app.get("/health", tags=["operations"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready", tags=["operations"])
async def readiness_check() -> JSONResponse:
    status, body = await database_ready()
    return JSONResponse(status_code=status, content=body)
