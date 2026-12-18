"""Compatibility entrypoint exposing the authenticated FastAPI application."""

from backend.config import settings
from backend.main import app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
