"""Uvicorn entry point: `python -m pm`."""

from __future__ import annotations

import uvicorn


def main() -> None:
    # One worker process (ARCHITECTURE.md section 12.1). Uvicorn binds to 127.0.0.1:8000.
    # No access log: the /auth/callback query string holds the code and the state (OPS-04).
    uvicorn.run("pm.main:create_app", factory=True, access_log=False)


if __name__ == "__main__":
    main()
