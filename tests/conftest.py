"""Shared fixtures for the container tests -- packet 003-local-stack."""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from container_support import build_image, remove_image_tag, require_docker_daemon, unique_name

TARGETS = ("app", "proxy", "proxy-dev", "web-dev")


@pytest.fixture(scope="session")
def images() -> Iterator[dict[str, str]]:
    """Build each Dockerfile target once per session with a unique tag. Remove the tags after."""
    require_docker_daemon(os.environ)
    repository = unique_name("image")
    tags = {target: f"{repository}:{target}" for target in TARGETS}
    try:
        for target, tag in tags.items():
            build_image(target, tag)
        yield tags
    finally:
        for tag in tags.values():
            remove_image_tag(tag)
