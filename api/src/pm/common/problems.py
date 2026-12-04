"""Fixed error bodies (RFC 9457 problem details, ARCHITECTURE.md 10.2).

The bodies never depend on the request, so they disclose nothing about the cause.
"""

from __future__ import annotations

from typing import Any

from fastapi.responses import JSONResponse

MEDIA_TYPE = "application/problem+json"

UNAUTHENTICATED: dict[str, Any] = {
    "type": "unauthenticated",
    "title": "Sign-in required.",
    "status": 401,
}
CSRF_REJECTED: dict[str, Any] = {
    "type": "csrf_rejected",
    "title": "The request was refused.",
    "status": 403,
}

# The OpenAPI description of the 401 response of a protected route.
UNAUTHENTICATED_RESPONSE: dict[int | str, dict[str, Any]] = {
    401: {
        "description": "No valid session.",
        "content": {MEDIA_TYPE: {"example": UNAUTHENTICATED}},
    }
}


def problem(body: dict[str, Any]) -> JSONResponse:
    return JSONResponse(body, status_code=int(body["status"]), media_type=MEDIA_TYPE)
