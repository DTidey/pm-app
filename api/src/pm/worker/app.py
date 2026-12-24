"""The Procrastinate application of the worker (ADR-0008, packet 104).

The tasks register on the module-level `app`. `connector()` builds the connection pool from the
runtime settings of the API: the runtime role, the same TLS rules and connect arguments, and no
new secret (spec 065 section g).
"""

from __future__ import annotations

from procrastinate import App, PsycopgConnector
from sqlalchemy.engine import make_url

from pm.config import RuntimeSettings
from pm.db.engine import driver_connect_args

# P (ARCHITECTURE.md 7.2 and 12.1): every job of this worker runs on the `default` queue.
DEFAULT_QUEUE = "default"
# The worker runs one job at a time, the periodic deferrer, the heartbeat and the job listener.
POOL_SIZE = 4

# The modules that define tasks, so a worker knows every task (`TaskNotFound` otherwise).
TASK_MODULES = ("pm.worker.stalled", "pm.worker.field_change")

# The connector without arguments is a placeholder. `run()` replaces it before it opens the app.
app = App(connector=PsycopgConnector(), import_paths=list(TASK_MODULES))


def conninfo(settings: RuntimeSettings) -> str:
    """The libpq URL of the runtime role: the API URL without the SQLAlchemy driver name.

    The URL settings check has already accepted only the TLS query keys (pm.config).
    """
    url = make_url(settings.database_url.get_secret_value()).set(drivername="postgresql")
    return url.render_as_string(hide_password=False)


def connector(settings: RuntimeSettings) -> PsycopgConnector:
    """The Procrastinate connection pool of the runtime role, with the API connect arguments."""
    return PsycopgConnector(
        conninfo=conninfo(settings),
        min_size=1,
        max_size=POOL_SIZE,
        kwargs=driver_connect_args(tls_required=settings.tls_required),
    )
