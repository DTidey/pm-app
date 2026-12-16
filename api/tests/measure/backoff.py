"""The reconnect delay of the web client (packet 053), for the burst tool.

A copy of `retryDelay()` in web/src/live.ts: a uniform random time from 1 second to
min(30 s, 5 s x 2^attempt). `test_backoff_matches_the_web_client` checks the constants against
the web client, so the burst models real clients.
"""

from __future__ import annotations

import math
import random as random_module
from collections.abc import Callable

MIN_RETRY_SECONDS = 1.0
MAX_RETRY_SECONDS = 30.0
FIRST_RETRY_CEILING_SECONDS = 5.0


def retry_delay(attempt: int, random: Callable[[], float]) -> float:
    """The wait in seconds before reconnect attempt `attempt` (0, 1, 2, ...)."""
    ceiling = min(MAX_RETRY_SECONDS, FIRST_RETRY_CEILING_SECONDS * 2.0 ** min(attempt, 16))
    # Round 2 (Codex finding 4): whole milliseconds, half up, as Math.round in the web client
    return (
        math.floor((MIN_RETRY_SECONDS + random() * (ceiling - MIN_RETRY_SECONDS)) * 1000 + 0.5)
        / 1000
    )


def first_delays(count: int, seed: int) -> list[float]:
    """The first reconnect delay of `count` clients that lost their connection together."""
    source = random_module.Random(seed)  # nosec B311 - a model of client jitter, not a secret
    return [retry_delay(0, source.random) for _ in range(count)]
