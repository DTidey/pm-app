"""The two cookies of the service (ARCHITECTURE.md 4.1).

Both use the `__Host-` prefix: `Secure`, `Path=/` and no `Domain`, so no other host can set or
read them. Both are `HttpOnly` and `SameSite=Lax`.
"""

from __future__ import annotations

from starlette.responses import Response

SESSION_COOKIE = "__Host-session"
LOGIN_COOKIE = "__Host-login"
LOGIN_COOKIE_SECONDS = 600


def set_cookie(response: Response, name: str, value: str, max_age: int | None = None) -> None:
    response.set_cookie(
        name, value, max_age=max_age, path="/", secure=True, httponly=True, samesite="lax"
    )


def clear_cookie(response: Response, name: str) -> None:
    # A browser accepts the deletion of a __Host- cookie only with the same attributes.
    response.delete_cookie(name, path="/", secure=True, httponly=True, samesite="lax")
