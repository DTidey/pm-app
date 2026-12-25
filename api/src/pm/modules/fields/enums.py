"""Field definition values shared by the table, the schemas and the services. No table here, so the
schemas can import it (import-linter, ARCHITECTURE.md 4.5)."""

from __future__ import annotations

from enum import StrEnum


class Tier(StrEnum):
    """CF-01 (C): organisation fields and project custom fields."""

    ORGANISATION = "organisation"
    PROJECT = "project"


class RecordType(StrEnum):
    """CF-02 (C). Spec 065 section f: Increment 3 serves `task` only."""

    PROJECT = "project"
    TASK = "task"
    RISK_ISSUE = "risk_issue"


class FieldType(StrEnum):
    """CF-03 (C): the nine field types."""

    TEXT = "text"
    LONG_TEXT = "long_text"
    NUMBER = "number"
    DATE = "date"
    SINGLE_SELECT = "single_select"
    MULTI_SELECT = "multi_select"
    PERSON = "person"
    CHECKBOX = "checkbox"
    URL = "url"


class FieldState(StrEnum):
    """CF-04 (C): active or retired. CF-09: never deleted."""

    ACTIVE = "active"
    RETIRED = "retired"


class Cardinality(StrEnum):
    """CF-16 (C, DEC-28.3): a single or multiple person field (`settings.cardinality`)."""

    SINGLE = "single"
    MULTIPLE = "multiple"


class OptionColour(StrEnum):
    """ARCHITECTURE.md 5.2 (P): option colours are palette names, never CSS (CSP-01). New: the
    palette. The screens of I3-14 map each name to a theme token."""

    GREY = "grey"
    RED = "red"
    ORANGE = "orange"
    YELLOW = "yellow"
    GREEN = "green"
    TEAL = "teal"
    BLUE = "blue"
    PURPLE = "purple"
    PINK = "pink"


SELECT_TYPES = frozenset({FieldType.SINGLE_SELECT, FieldType.MULTI_SELECT})

# CF-11 (C): the definition limits.
ORGANISATION_FIELDS_MAX = 50  # active organisation fields for each record type
PROJECT_FIELDS_MAX = 30  # active project custom fields for each project
OPTIONS_MAX = 100  # options of one select field
# DEC-52.13 (C): 01-work-management, section 12.1.
LABEL_MAX = 100
HELP_TEXT_MAX = 500
OPTION_LABEL_MAX = 100
# New (packet 084): the number settings of CF-04. Six decimal places is the CF-11 value limit.
DECIMAL_PLACES_MAX = 6
UNIT_MAX = 20
DISPLAY_ORDER_MAX = 1_000_000

# ARCHITECTURE.md 5.2 (P): `f_` and 6 lower-case base-32 characters, for example `f_7k2m9q`. The
# examples there use the Crockford alphabet: digits and letters without i, l, o and u.
KEY_ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
KEY_PATTERN = "^f_[0-9a-hjkmnp-tv-z]{6}$"
OPTION_ID_PATTERN = "^opt_[0-9a-hjkmnp-tv-z]{6}$"

# CF-12 (C), AC-23 rule 7: the administrator audit actions of the definition changes.
CREATED_ACTION = "field.created"
CHANGED_ACTION = "field.changed"
RETIRED_ACTION = "field.retired"
RESTORED_ACTION = "field.restored"
PROMOTED_ACTION = "field.promoted"
CARD_FIELDS_ACTION = "project.card_fields_changed"


# ---- CF-10: type conversions and option removal (packet 110, spec 065 sections f and g) ----


class ChangeKind(StrEnum):
    """The two CF-10 changes. Both run as one `apply_field_change` job."""

    CONVERT = "convert"
    REMOVE_OPTION = "remove_option"


class ChangeState(StrEnum):
    """Spec 065 section g: the states of a `field_change` row."""

    PENDING_DISPATCH = "pending_dispatch"
    DISPATCHED = "dispatched"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


ACTIVE_CHANGE_STATES = (
    ChangeState.PENDING_DISPATCH,
    ChangeState.DISPATCHED,
    ChangeState.RUNNING,
)


class ChangeError(StrEnum):
    """The safe reason of a failed change. A code only: no label, value or actor detail."""

    DENIED = "denied"  # the authority or LIF-03 check in the job transaction refused it
    NOT_APPLICABLE = "not_applicable"  # the definition no longer fits the request
    ATTEMPTS_EXHAUSTED = "attempts_exhausted"  # 3 runs across all job IDs
    JOB_CANCELLED = "job_cancelled"  # the job ended `cancelled` or `aborted`
    JOB_MISSING = "job_missing"  # the job row is gone, so the run count is not known


# C (CF-10, CF-16): the safe conversions. Each pair is (from type, to type). The person pair is
# single to multiple people: the type stays `person` and the cardinality changes.
CONVERSIONS = frozenset(
    {
        (FieldType.TEXT, FieldType.LONG_TEXT),
        (FieldType.SINGLE_SELECT, FieldType.MULTI_SELECT),
        (FieldType.NUMBER, FieldType.TEXT),
        (FieldType.DATE, FieldType.TEXT),
        (FieldType.PERSON, FieldType.PERSON),
    }
)
CHANGE_RUNS_MAX = 3  # spec 065 section j: CF-10 job attempts, across all job IDs

# CF-12 (C): the administrator audit actions of the definition changes of a CF-10 job.
CONVERTED_ACTION = "field.converted"
OPTION_REMOVED_ACTION = "field.option_removed"
