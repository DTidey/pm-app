"""A real worker process for the packet 110 process tests. Not a test module.

It runs the `pm.worker` entry point with two test hooks:
- `P110_HEARTBEAT`: the heartbeat interval in seconds, so a short stall limit in the test sees
  only a stopped or killed worker as stalled
- `P110_PAUSE_AFTER_CLAIM`: after each claim that succeeds, the process prints
  `claimed <job_id> <run>` and waits this many seconds. The test sends `SIGSTOP` or `SIGKILL`
  to this process in that window.

The test starts the process with `PM_DATABASE_URL` of the testcontainers runtime role.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

from pm.modules.fields import apply
from pm.worker import runner
from pm.worker.__main__ import main

runner.HEARTBEAT_SECONDS = float(os.environ.get("P110_HEARTBEAT", "0.5"))
PAUSE = float(os.environ.get("P110_PAUSE_AFTER_CLAIM", "0"))
_claim = apply.claim


async def _claim_then_pause(engine: Any, execution: apply.Execution) -> bool:
    owned = await _claim(engine, execution)
    if owned:
        print(f"claimed {execution.job_id} {execution.run}", flush=True)
        if PAUSE:
            await asyncio.sleep(PAUSE)
    return owned


apply.claim = _claim_then_pause

if __name__ == "__main__":
    main()
