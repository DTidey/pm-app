"""The FIX-02 scale profile: the counts (C, FIX-02) and the workload assumptions of packet 046.

FIX-02 gives 350 accounts, 20 teams, 500 projects, 40,000 project tasks, 10,000 operational tasks
and a largest board of 5,000 tasks. The other numbers here are workload assumptions, not business
limits (FIX-02). Account numbers run from 1 to 350 and never depend on the seed.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from pm.modules.projects.enums import LifecycleStatus
from pm.modules.tasks.enums import WorkflowState

GENERATOR_VERSION = 4  # 4: 20 workload Contributors and 10 workload viewers (round 4)
DEFAULT_SEED = 46
MAX_DIVISOR = 100
_VOLUME_GCD = 5_000  # the largest board; every task volume is a multiple of it

# Accounts (FIX-02, 04 "About 50 contributors, 200-300 portfolio readers").
ACCOUNTS = 350
ADMINISTRATORS = range(1, 6)
CONTRIBUTORS = range(6, 56)
VIEWERS = range(56, 351)
SUSPENDED = frozenset((*range(51, 56), *range(341, 351)))
# AT-32: 30 accounts across contributors and viewers, all enabled. Round 4 (David): 20
# Contributors, so most workload accounts read task boards, and 10 Portfolio viewers.
WORKLOAD = (*range(6, 26), *range(56, 66))
# Workload viewers with no membership and no user grant: organisation projects only.
ORG_ONLY_VIEWERS = range(56, 61)

# Teams: the last team is retired (a denied path, DEC-32.1).
TEAMS = 20
RETIRED_TEAM = TEAMS - 1  # team index, 0-based
RETIRED_MEMBERS = (14, 15, 30, 61, 62, 100)
VIEWER_TEAM_SHARES = {0: 40, 1: 50, 2: 10}  # percent of viewers with 0, 1 or 2 teams

PROJECTS = 500
LARGEST_BOARD_TEAMS = 4
LARGEST_BOARD_TEAM_GRANTS = 2
# AT-32 "large/restricted boards": workload Contributors who read and write the largest board.
LARGEST_BOARD_WORKLOAD_WRITERS = 2
LONG_TEXT_PROJECTS = 10
ARCHIVED_PROJECTS = 25
SHORT_PROJECT_DESCRIPTIONS = 60  # percent of the projects without long text
LIFECYCLE = {
    LifecycleStatus.PLANNED: 75,
    LifecycleStatus.ACTIVE: 275,
    LifecycleStatus.ON_HOLD: 50,
    LifecycleStatus.COMPLETED: 60,
    LifecycleStatus.CANCELLED: 40,
}


class GrantClass(StrEnum):
    """The access path of a project (AC-03, AC-04)."""

    ORGANISATION = "organisation"
    ORGANISATION_TEAM = "organisation_team"  # organisation visibility and a team grant
    TEAM = "team"
    USER = "user"
    BOTH = "both"
    RETIRED_TEAM_ONLY = "retired_team_only"  # denied: a retired team gives no access
    SUSPENDED_USER_ONLY = "suspended_user_only"  # denied: suspension wins
    NO_GRANT = "no_grant"  # owner and administrators only


GRANT_CLASSES = {
    GrantClass.ORGANISATION: 330,
    GrantClass.ORGANISATION_TEAM: 20,
    GrantClass.TEAM: 50,
    GrantClass.USER: 40,
    GrantClass.BOTH: 30,
    GrantClass.RETIRED_TEAM_ONLY: 10,
    GrantClass.SUSPENDED_USER_ONLY: 5,
    GrantClass.NO_GRANT: 15,
}

# Task shares in percent of each task group (largest board, other project tasks, operational).
STATE_SHARES = {
    WorkflowState.TODO: 30,
    WorkflowState.IN_PROGRESS: 25,
    WorkflowState.BLOCKED: 10,
    WorkflowState.DONE: 35,
}
ASSIGNEE_SHARES = {0: 30, 1: 50, 2: 20}  # 2 stands for "several": 2 to 4 assignees
MAX_ASSIGNEES = 4
LONG_TEXT_TASKS = 2
SHORT_TASK_DESCRIPTIONS = 50
ARCHIVED_TASKS = 3  # outside the largest board only
DONE_IN_WINDOW = 40  # percent of Done tasks inside the KX-05 window, outside the largest board


@dataclass(frozen=True)
class ScaleProfile:
    """The task volumes for one divisor. Accounts, teams, projects and grants never scale."""

    divisor: int = 1

    def __post_init__(self) -> None:
        if not 1 <= self.divisor <= MAX_DIVISOR or _VOLUME_GCD % self.divisor:
            raise ValueError(f"the divisor must divide {_VOLUME_GCD} and be 1 to {MAX_DIVISOR}")

    @property
    def project_tasks(self) -> int:
        return 40_000 // self.divisor

    @property
    def operational_tasks(self) -> int:
        return 10_000 // self.divisor

    @property
    def largest_board(self) -> int:
        return 5_000 // self.divisor


FULL = ScaleProfile()


def quota[T](shares: dict[T, int], total: int) -> list[T]:
    """`total` class labels, each class at its share of the total (largest remainder method)."""
    weight = sum(shares.values())
    exact = {label: share * total / weight for label, share in shares.items()}
    counts = {label: int(value) for label, value in exact.items()}
    by_remainder = sorted(shares, key=lambda label: counts[label] - exact[label])
    for label in by_remainder[: total - sum(counts.values())]:
        counts[label] += 1
    return [label for label in shares for _ in range(counts[label])]
