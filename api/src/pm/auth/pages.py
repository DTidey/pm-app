"""Fixed HTML pages of the sign-in routes. They hold no request data and no script."""

from __future__ import annotations

from fastapi.responses import HTMLResponse

_TEMPLATE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>{title}</title></head>
<body>
<main>
<h1>{title}</h1>
<p>{message}</p>
<p><a href="/auth/login">Sign in</a></p>
</main>
</body>
</html>
"""


def page(title: str, message: str, status_code: int = 200) -> HTMLResponse:
    return HTMLResponse(_TEMPLATE.format(title=title, message=message), status_code=status_code)


def signed_out() -> HTMLResponse:
    return page("Signed out", "You are signed out of the service.")


def sign_in_failed(status_code: int) -> HTMLResponse:
    return page("Sign-in failed", "The sign-in did not complete. Try again.", status_code)


def suspended() -> HTMLResponse:
    return page(
        "Access suspended",
        "Your access to this service is suspended. Contact a service administrator.",
        403,
    )
