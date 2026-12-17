"""DataFlow HTTP application."""

import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from dataflow.infrastructure.readiness import readiness

app = FastAPI(
    title="DataFlow API",
    summary="Data ingestion and pipeline operations",
    version="0.1.0",
)


@app.get("/health", tags=["operations"])
async def health_check() -> dict[str, str]:
    """Report that the API process is responsive."""
    return {"status": "ok"}


@app.get("/ready", tags=["operations"])
async def readiness_check() -> JSONResponse:
    """Report whether configured dependencies are reachable."""
    status_code, body = await readiness(os.environ.get("DATAFLOW_DATABASE_URL"))
    return JSONResponse(status_code=status_code, content=body)
