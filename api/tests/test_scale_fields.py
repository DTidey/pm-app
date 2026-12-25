"""The custom field data of the FIX-02 scale profile -- packet 112 AC4 and AC5.

C (FIX-02, CF-11, DEC-16), spec 065 build row I3-20: 50 active organisation task fields, 30
project custom fields on the largest board and one select field with 100 options, with dense and
skewed values. In memory, no database: `test_scale_load.py` loads the same rows.
"""

from __future__ import annotations

import datetime
import json
import re
from collections import Counter
from functools import cache
from typing import Any

from pm.modules.fields.enums import KEY_PATTERN, OPTION_ID_PATTERN, FieldType
from pm.modules.fields.values import normalise
from pm.operator.scale import profile as p
from pm.operator.scale.fields import BIG_SELECT_DENSITY, PROJECT_DENSITY, SPARSE
from pm.operator.scale.generate import generate
from pm.operator.scale.rows import ScaleData

REFERENCE = datetime.datetime(2026, 12, 12, tzinfo=datetime.UTC)
ISSUER = "https://issuer.example.test"
DENSE = ("Priority", "Estimate", "Due date", "Approved", "Owner")


@cache
def data(seed: int = p.DEFAULT_SEED, divisor: int = 10) -> ScaleData:
    return generate(seed, REFERENCE, ISSUER, p.ScaleProfile(divisor))


def _definitions(scale: ScaleData) -> list[dict[str, Any]]:
    table = scale.table("field_definition")
    rows = [dict(zip(table.columns, row, strict=True)) for row in table.rows]
    for row in rows:
        row["settings"] = json.loads(row["settings"])
    return rows


def _values(scale: ScaleData) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Each task row as a dict, with its decoded custom values."""
    table = scale.table("task")
    rows = [dict(zip(table.columns, row, strict=True)) for row in table.rows]
    return [(row, json.loads(row["custom_values"])) for row in rows]


def _by_label(scale: ScaleData) -> dict[str, dict[str, Any]]:
    return {row["label"]: row for row in _definitions(scale)}


# AC4 (FIX-02, CF-11): 50 active organisation task fields and 30 active project custom fields on
# the largest board, each tier with all nine types, and one select field with 100 options.
def test_definition_counts() -> None:
    scale = data()
    rows = _definitions(scale)
    organisation = [r for r in rows if r["tier"] == "organisation"]
    project = [r for r in rows if r["tier"] == "project"]
    assert (len(organisation), len(project)) == (50, 30)
    assert all(r["state"] == "active" and r["record_type"] == "task" for r in rows)
    assert {r["project_id"] for r in project} == {scale.largest_project}
    assert {r["type"] for r in organisation} == {r["type"] for r in project} == set(FieldType)
    sizes = [len(r["settings"].get("options", [])) for r in rows]
    assert sizes.count(100) == 1 and max(sizes) == 100


# AC4 (FIX-02 "realistic density", spec 065 section j "dense custom fields"): exact densities of
# the workload assumptions, and project values only on the largest board.
def test_densities() -> None:
    scale = data()
    tasks = _values(scale)
    labels = _by_label(scale)
    counts = Counter(key for _row, values in tasks for key in values)
    total = len(tasks)
    assert all(counts[labels[label]["key"]] == total for label in DENSE)
    assert counts[labels["Component"]["key"]] == round(BIG_SELECT_DENSITY * total)
    sparse = [r for r in labels.values() if r["label"].startswith("Organisation ")]
    assert all(counts[r["key"]] == round(SPARSE * total) for r in sparse)
    largest = sum(1 for row, _ in tasks if row["project_id"] == scale.largest_project)
    project_keys = {r["key"] for r in labels.values() if r["tier"] == "project"}
    assert all(counts[key] == round(PROJECT_DENSITY * largest) for key in project_keys)
    off_board = [v for row, v in tasks if row["project_id"] != scale.largest_project]
    assert not any(project_keys & set(values) for values in off_board)


# AC4 (spec 065 section j "skewed data"): Priority is half Medium, and the 100-option select
# follows a Zipf skew: option 1 is the most frequent, far above option 100.
def test_skew() -> None:
    scale = data(divisor=1)
    labels = _by_label(scale)
    tasks = _values(scale)
    priority = labels["Priority"]
    medium = priority["settings"]["options"][1]["id"]
    shares = Counter(values[priority["key"]] for _row, values in tasks)
    assert 0.45 < shares[medium] / len(tasks) < 0.55
    component = labels["Component"]
    options = [o["id"] for o in component["settings"]["options"]]
    spread = Counter(v[component["key"]] for _r, v in tasks if component["key"] in v)
    assert spread.most_common(1)[0][0] == options[0]
    assert spread[options[0]] > 20 * spread[options[-1]]


# AC4 (CF-11, ARCHITECTURE.md 5.2): every value is in its stored form and inside the CF-11
# limits. A person value names the creator or an assignee of the task, an eligible writer.
def test_values_are_valid() -> None:
    scale = data()
    definitions = {r["key"]: r for r in _definitions(scale)}
    assignees: dict[Any, set[str]] = {}
    for task_id, user_id, *_rest in scale.table("task_assignment").rows:
        assignees.setdefault(task_id, set()).add(str(user_id))
    for row, values in _values(scale):
        writers = assignees.get(row["id"], set()) | {str(row["created_by"])}
        for key, raw in values.items():
            definition = definitions[key]
            kind = FieldType(definition["type"])
            assert normalise(kind, definition["settings"], raw) == raw, (key, raw)
            if kind is FieldType.PERSON:
                assert set(raw) <= writers


# Adversarial (CF-04, CF-14): every key and option ID has the generated form and is unique
# across the whole profile.
def test_keys_and_option_ids_are_unique() -> None:
    rows = _definitions(data())
    keys = [r["key"] for r in rows]
    options = [o["id"] for r in rows for o in r["settings"].get("options", [])]
    assert len(set(keys)) == len(keys) and len(set(options)) == len(options)
    assert all(re.fullmatch(KEY_PATTERN, key) for key in keys)
    assert all(re.fullmatch(OPTION_ID_PATTERN, option) for option in options)


# Adversarial (FIX-02, CF-02): the separate fixture check. No project custom field targets a
# project record, and no organisation field names a project.
def test_no_project_field_targets_a_project() -> None:
    for row in _definitions(data()):
        assert row["record_type"] == "task"
        assert (row["tier"] == "project") == (row["project_id"] is not None)


# Adversarial (FIX-01 method, FIX-03): the same seed gives the same definitions and values.
# Another seed gives other keys, so no key is a constant.
def test_field_data_is_deterministic() -> None:
    first = data()
    again = generate(p.DEFAULT_SEED, REFERENCE, ISSUER, p.ScaleProfile(10))
    assert first.table("field_definition").rows == again.table("field_definition").rows
    assert [r[-1] for r in first.table("task").rows] == [r[-1] for r in again.table("task").rows]
    other = {r["key"] for r in _definitions(data(seed=47))}
    assert not other & {r["key"] for r in _definitions(first)}
