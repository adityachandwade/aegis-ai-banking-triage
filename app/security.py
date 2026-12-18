import logging
import os
import secrets

from fastapi import Header, HTTPException

logger = logging.getLogger("aegis.security")


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = os.getenv("AEGIS_API_KEY")
    if not expected:
        logger.warning("AEGIS_API_KEY is not set: the API is unauthenticated.")
        return
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")