"""Entrypoint tương thích cho uvicorn main:app."""
from backend.app.main import app

__all__ = ["app"]
