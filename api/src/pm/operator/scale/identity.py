"""Deterministic IDs, random streams and times of the scale profile."""

from __future__ import annotations

import datetime
import random
import uuid

_MS_MASK = (1 << 48) - 1
_RAND_B_BITS = 62
SECOND = datetime.timedelta(seconds=1)
DAY = datetime.timedelta(days=1)


def stream(seed: int, part: str) -> random.Random:
    """One random stream for each part. A string seed is hashed with SHA-512 (seed version 2),
    so the stream is the same in every process. A new part never changes an existing one.

    Reproducible synthetic data is the purpose (FIX-01, FIX-02). No value is a secret."""
    return random.Random(f"fix02:{seed}:{part}")  # nosec B311


def uuid7(moment: datetime.datetime, rng: random.Random) -> uuid.UUID:
    """A valid UUIDv7 (RFC 9562): the Unix time in milliseconds, then seeded random bits."""
    millis = int(moment.timestamp() * 1000) & _MS_MASK
    bits = rng.getrandbits(74)
    rand_a, rand_b = bits >> _RAND_B_BITS, bits & ((1 << _RAND_B_BITS) - 1)
    value = millis << 80 | 0x7 << 76 | rand_a << 64 | 0b10 << _RAND_B_BITS | rand_b
    return uuid.UUID(int=value)


def seconds_before(
    moment: datetime.datetime, rng: random.Random, low: datetime.timedelta, high: datetime.timedelta
) -> datetime.datetime:
    """A whole-second time between `high` and `low` before `moment`."""
    offset = rng.randint(int(low.total_seconds()), int(high.total_seconds()))
    return moment - datetime.timedelta(seconds=offset)
