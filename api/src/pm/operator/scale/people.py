"""Accounts, teams and memberships of the scale profile."""

from __future__ import annotations

import datetime
import random
import uuid
from dataclasses import dataclass, field

from pm.auth.models import Role
from pm.modules.teams.enums import TEAM_NAME_MAX
from pm.operator.scale import profile as p
from pm.operator.scale.identity import DAY, SECOND, stream, uuid7
from pm.operator.scale.rows import TableRows
from pm.operator.scale.text import exact_length, sentence

USER_COLUMNS = (
    "id", "okta_issuer", "okta_subject", "name", "email", "role", "suspended", "created_at",
    "updated_at",
)  # fmt: skip
TEAM_COLUMNS = (
    "id", "name", "description", "retired", "created_at", "created_by", "updated_at", "updated_by",
)  # fmt: skip
MEMBERSHIP_COLUMNS = ("team_id", "user_id", "created_at", "created_by")


def subject(number: int) -> str:
    return f"fix02-user-{number:04d}"


def role_of(number: int) -> Role:
    if number in p.ADMINISTRATORS:
        return Role.SERVICE_ADMINISTRATOR
    if number in p.CONTRIBUTORS:
        return Role.CONTRIBUTOR
    return Role.PORTFOLIO_VIEWER


def is_writer(number: int) -> bool:
    """An enabled Contributor or administrator: a task reader and a possible assignee."""
    return role_of(number) is not Role.PORTFOLIO_VIEWER and number not in p.SUSPENDED


@dataclass
class People:
    users: dict[int, uuid.UUID]
    teams: list[uuid.UUID]
    # The active teams of each account (team indexes). The retired team gives no access.
    active_teams: dict[int, set[int]]
    members: dict[int, set[int]] = field(default_factory=dict)  # team index -> account numbers

    @property
    def operator(self) -> uuid.UUID:
        """The first administrator: `created_by` of teams, memberships, projects and grants."""
        return self.users[p.ADMINISTRATORS[0]]


def _users(
    seed: int, reference: datetime.datetime, issuer: str
) -> tuple[TableRows, dict[int, uuid.UUID]]:
    rng = stream(seed, "user")
    table = TableRows("user", USER_COLUMNS)
    ids: dict[int, uuid.UUID] = {}
    for number in range(1, p.ACCOUNTS + 1):
        created = reference - 500 * DAY + number * 60 * SECOND
        ids[number] = uuid7(created, rng)
        table.rows.append(
            (ids[number], issuer, subject(number), f"Scale user {number:04d}",
             f"{subject(number)}@example.invalid", role_of(number).value,
             number in p.SUSPENDED, created, created)
        )  # fmt: skip
    return table, ids


def _teams(seed: int, reference: datetime.datetime, operator: uuid.UUID) -> TableRows:
    rng = stream(seed, "team")
    table = TableRows("team", TEAM_COLUMNS)
    for index in range(p.TEAMS):
        created = reference - 480 * DAY + index * 60 * SECOND
        name = f"Scale team {index + 1:02d} {rng.choice(('north', 'south', 'east', 'west'))}"
        if index == 0:  # one name at the maximum length (01-work-management, section 12.1)
            name = exact_length(rng, name, TEAM_NAME_MAX)
        description = sentence(rng, 5, 15) if rng.random() < 0.7 else None
        retired = index == p.RETIRED_TEAM
        team_id = uuid7(created, rng)
        row = (team_id, name, description, retired, created, operator, created, operator)
        table.rows.append(row)
    return table


def _contributor_teams(number: int, rng: random.Random) -> set[int]:
    """Two fixed active teams, so every active team has at least two enabled writers, and a
    third team for half of the Contributors."""
    index = number - p.CONTRIBUTORS[0]
    active = p.TEAMS - 1
    teams = {index % active, (index + 7) % active}
    if rng.random() < 0.5:
        teams.add(rng.randrange(active))
    return teams


def _viewer_teams(rng: random.Random) -> dict[int, set[int]]:
    viewers = [n for n in p.VIEWERS if n not in p.ORG_ONLY_VIEWERS]
    classes = p.quota(p.VIEWER_TEAM_SHARES, len(viewers))
    rng.shuffle(classes)
    active = range(p.TEAMS - 1)
    pairs = zip(viewers, classes, strict=True)
    return {n: set(rng.sample(active, size)) for n, size in pairs}


def _memberships(seed: int, reference: datetime.datetime, people: People) -> TableRows:
    rng = stream(seed, "team_membership")
    teams = {n: _contributor_teams(n, rng) for n in p.CONTRIBUTORS}
    teams |= _viewer_teams(rng)
    table = TableRows("team_membership", MEMBERSHIP_COLUMNS)
    created = reference - 470 * DAY
    for number in sorted(teams):
        people.active_teams[number] = set(teams[number])
    for number in p.RETIRED_MEMBERS:
        teams.setdefault(number, set()).add(p.RETIRED_TEAM)
    for number in sorted(teams):
        for index in sorted(teams[number]):
            people.members.setdefault(index, set()).add(number)
            row = (people.teams[index], people.users[number], created, people.operator)
            table.rows.append(row)
    return table


def generate_people(
    seed: int, reference: datetime.datetime, issuer: str
) -> tuple[People, list[TableRows]]:
    users, ids = _users(seed, reference, issuer)
    teams = _teams(seed, reference, ids[p.ADMINISTRATORS[0]])
    people = People(users=ids, teams=[row[0] for row in teams.rows], active_teams={})
    memberships = _memberships(seed, reference, people)
    return people, [users, teams, memberships]
