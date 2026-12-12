"""Synthetic text of the scale profile: short sentences and text at an exact length.

The words are invented work words, with some non-ASCII letters. No text names a real person.
"""

from __future__ import annotations

import random

WORDS = (
    "agree", "audit", "backlog", "baseline", "budget", "café", "checklist", "cut-over", "data",
    "deploy", "design", "draft", "estimate", "extract", "feedback", "forecast", "guide", "handover",
    "index", "intake", "invoice", "label", "ledger", "migrate", "milestone", "naïve", "outline",
    "pilot", "plan", "portal", "release", "report", "review", "roadmap", "schema", "scope",
    "service", "staging", "survey", "template", "test", "timeline", "training", "update",
    "vendor", "workshop", "Zürich", "überblick",
)  # fmt: skip


def sentence(rng: random.Random, low: int, high: int) -> str:
    words = [rng.choice(WORDS) for _ in range(rng.randint(low, high))]
    return " ".join(words).capitalize()


def exact_length(rng: random.Random, prefix: str, length: int, *, paragraphs: bool = False) -> str:
    """Text of exactly `length` characters that starts with `prefix` and ends with a letter.
    With `paragraphs`, some word breaks are blank lines (a long description)."""
    parts = [prefix]
    size = len(prefix)
    while size < length:
        separator = "\n\n" if paragraphs and rng.random() < 0.02 else " "
        word = rng.choice(WORDS)
        parts.append(separator + word)
        size += len(separator) + len(word)
    text = "".join(parts)[:length]
    return text if not text[-1].isspace() else text[:-1] + "x"
