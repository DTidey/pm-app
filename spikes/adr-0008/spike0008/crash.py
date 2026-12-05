"""Crash points: the process sends SIGKILL to itself, a real kill with no clean-up.

SPIKE_CRASH turns points on, separated by commas:
- "point:0.05" kills at each pass of the point with probability 0.05
- "point@3" kills at the third pass of the point.
SPIKE_PAUSE="point:seconds" makes `pause()` wait at a point. SPIKE_CRASH_SEED fixes the random
sequence. Every crash appends one line to SPIKE_CRASH_LOG, so
the test can count the crashes at each point.
"""

from __future__ import annotations

import asyncio
import os
import random
import signal
import time

_PROBABILITY: dict[str, float] = {}
_NTH: dict[str, int] = {}
for _item in filter(None, os.environ.get("SPIKE_CRASH", "").split(",")):
    if "@" in _item:
        _name, _, _n = _item.partition("@")
        _NTH[_name] = int(_n)
    else:
        _name, _, _prob = _item.partition(":")
        _PROBABILITY[_name] = float(_prob or "1")
_RANDOM = random.Random(os.environ.get("SPIKE_CRASH_SEED"))
_PASSES: dict[str, int] = {}


def point(name: str) -> None:
    """Kill this process at the named point if the configuration says so."""
    _PASSES[name] = _PASSES.get(name, 0) + 1
    hit = _NTH.get(name) == _PASSES[name]
    prob = _PROBABILITY.get(name)
    if not hit and (prob is None or _RANDOM.random() >= prob):
        return
    log = os.environ.get("SPIKE_CRASH_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as handle:
            handle.write(f"{time.time():.3f} {os.getpid()} {name}\n")
    os.kill(os.getpid(), signal.SIGKILL)


_PAUSES: dict[str, float] = {}
for _item in filter(None, os.environ.get("SPIKE_PAUSE", "").split(",")):
    _name, _, _seconds = _item.partition(":")
    _PAUSES[_name] = float(_seconds)


async def pause(name: str) -> None:
    """Wait at the named point (SPIKE_PAUSE="point:seconds"), so a test can stop the process."""
    seconds = _PAUSES.get(name)
    if seconds:
        await asyncio.sleep(seconds)
