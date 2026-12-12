"""FastAPI application entry point."""

from fastapi import FastAPI

app = FastAPI(
    title="DataFlow API",
    summary="API for reliable data ingestion and pipeline operations.",
    version="0.1.0",
)


@app.get("/health", tags=["operations"])
async def health_check() -> dict[str, str]:
    """Report that the API process is responsive."""
    return {"status": "ok"}
