"""Minimal HS256 JWT helpers for signed browser session cookies."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from observa.config.settings import get_settings
from fastapi import Response

SESSION_COOKIE_NAME = "observa_session"
SESSION_IDLE_TIMEOUT = timedelta(days=7)
_DEV_SESSION_SECRET = secrets.token_urlsafe(48)


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _secret() -> bytes:
    settings = get_settings()
    secret = settings.SESSION_SECRET
    if secret:
        return secret.encode("utf-8")
    if settings.is_prod:
        raise RuntimeError("SESSION_SECRET must be configured in production")
    return _DEV_SESSION_SECRET.encode("utf-8")


def create_session_token(
    session_id: UUID,
    user_id: UUID,
    expires_at: datetime,
) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sid": str(session_id),
        "sub": str(user_id),
        "exp": int(expires_at.timestamp()),
    }
    signing_input = ".".join(
        (
            _b64encode(json.dumps(header, separators=(",", ":")).encode()),
            _b64encode(json.dumps(payload, separators=(",", ":")).encode()),
        )
    )
    signature = hmac.new(_secret(), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64encode(signature)}"


def decode_session_token(token: str) -> dict[str, Any]:
    try:
        header_part, payload_part, signature_part = token.split(".")
        signing_input = f"{header_part}.{payload_part}"
        expected = hmac.new(
            _secret(), signing_input.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(expected, _b64decode(signature_part)):
            raise ValueError("Invalid token signature")

        header = json.loads(_b64decode(header_part))
        payload = json.loads(_b64decode(payload_part))
        if (
            not isinstance(header, dict)
            or header.get("alg") != "HS256"
            or header.get("typ") != "JWT"
        ):
            raise ValueError("Unsupported token algorithm")
        if not isinstance(payload, dict):
            raise ValueError("Invalid token payload")
        if not isinstance(payload.get("sid"), str) or not isinstance(
            payload.get("sub"), str
        ):
            raise ValueError("Missing session claims")
        if not isinstance(payload.get("exp"), int):
            raise ValueError("Invalid token expiration")
        if payload["exp"] <= int(datetime.now().timestamp()):
            raise ValueError("Session token expired")
        UUID(payload["sid"])
        UUID(payload["sub"])
        return payload
    except (
        ValueError,
        TypeError,
        KeyError,
        json.JSONDecodeError,
        UnicodeDecodeError,
        binascii.Error,
    ) as exc:
        raise ValueError("Invalid session token") from exc


def set_session_cookie(
    response: Response,
    session_id: UUID,
    user_id: UUID,
    expires_at: datetime,
) -> None:
    settings = get_settings()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=create_session_token(session_id, user_id, expires_at),
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
        max_age=max(0, int((expires_at - datetime.now(UTC)).total_seconds())),
    )

