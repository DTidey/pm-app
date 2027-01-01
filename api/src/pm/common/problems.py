"""Fixed error bodies (RFC 9457 problem details, ARCHITECTURE.md 10.2).

The bodies never depend on the request, so they disclose nothing about the cause.
"""

from __future__ import annotations

from typing import Any

from fastapi.responses import JSONResponse

MEDIA_TYPE = "application/problem+json"

UNAUTHENTICATED: dict[str, Any] = {
    "type": "unauthenticated",
    "title": "Sign-in required.",
    "status": 401,
}
# Packet 051 (DEC-48): a read whose X-PM-CSRF-Token is not the token of the session cookie. The
# client reads /api/v1/me again, as after a lost session.
SESSION_CHANGED: dict[str, Any] = {
    "type": "session_changed",
    "title": "The session changed. Read /api/v1/me again.",
    "status": 401,
}
CSRF_REJECTED: dict[str, Any] = {
    "type": "csrf_rejected",
    "title": "The request was refused.",
    "status": 403,
}

# Packet 008: a missing record and a record that the actor cannot see get the same body.
NOT_FOUND: dict[str, Any] = {
    "type": "not_found",
    "title": "The record was not found.",
    "status": 404,
}
FORBIDDEN: dict[str, Any] = {
    "type": "forbidden",
    "title": "The action is not allowed.",
    "status": 403,
}
INVALID_CURSOR: dict[str, Any] = {
    "type": "invalid_cursor",
    "title": "The cursor is not valid.",
    "status": 400,
}
# Packet 012: a missing, invisible or unusable record named in a request body.
INVALID_REFERENCE: dict[str, Any] = {
    "type": "invalid_reference",
    "title": "A referenced record is not available.",
    "status": 422,
}
# Packet 012 (CON-01): a stale revision. The answer adds `current`, the record as the actor sees
# it now.
REVISION_CONFLICT: dict[str, Any] = {
    "type": "revision_conflict",
    "title": "The record changed. Reload it and try again.",
    "status": 409,
}
# Packet 018: conflicts with the current state of an administration write.
LAST_ADMINISTRATOR: dict[str, Any] = {
    "type": "last_administrator",
    "title": "At least one enabled service administrator must remain.",
    "status": 409,
}
TEAM_NAME_TAKEN: dict[str, Any] = {
    "type": "team_name_taken",
    "title": "A team with this name exists.",
    "status": 409,
}
TEAM_RETIRED: dict[str, Any] = {
    "type": "team_retired",
    "title": "The team is retired.",
    "status": 409,
}
TEAM_HAS_OUTSTANDING_WORK: dict[str, Any] = {
    "type": "team_has_outstanding_work",
    "title": "The team has outstanding tasks.",
    "status": 409,
}
MEMBERSHIP_EXISTS: dict[str, Any] = {
    "type": "membership_exists",
    "title": "The user is already a member of the team.",
    "status": 409,
}
# Packet 017 (KX-10): the task left the intended column or board, or both neighbours left. The
# answer adds `current`, the card as the actor sees it now.
REORDER_CONFLICT: dict[str, Any] = {
    "type": "reorder_conflict",
    "title": "The card moved. Reload the column and try again.",
    "status": 409,
}
# Packet 017 (KX-04 paging guarantees): the loaded range or the total of the column changed.
COLUMN_CHANGED: dict[str, Any] = {
    "type": "column_changed",
    "title": "The column changed. Reload it.",
    "status": 409,
}
WRITE_CONFLICT_RETRY: dict[str, Any] = {
    "type": "write_conflict_retry",
    "title": "Try the request again.",
    "status": 503,
}


def _response(description: str, body: dict[str, Any]) -> dict[str, Any]:
    return {"description": description, "content": {MEDIA_TYPE: {"example": body}}}


# The OpenAPI descriptions of the error responses of protected routes.
# Packet 051: `GET /api/v1/me` and the writes do not check the token of a read, so their 401 is
# `unauthenticated` only. The writes refuse a wrong token with `csrf_rejected` (403).
SESSION_REQUIRED_RESPONSE: dict[int | str, dict[str, Any]] = {
    401: _response("No valid session.", UNAUTHENTICATED)
}
# Packet 051 (DEC-48): the 401 of a read that checks the token of the session.
UNAUTHENTICATED_RESPONSE: dict[int | str, dict[str, Any]] = {
    401: {
        "description": "No valid session (`unauthenticated`), or `X-PM-CSRF-Token` is not the"
        " token of the session cookie (`session_changed`).",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    "unauthenticated": {"value": UNAUTHENTICATED},
                    "session_changed": {"value": SESSION_CHANGED},
                }
            }
        },
    }
}
NOT_FOUND_RESPONSE: dict[int | str, dict[str, Any]] = {
    404: _response("The record does not exist, or the actor cannot see it.", NOT_FOUND)
}
FORBIDDEN_RESPONSE: dict[int | str, dict[str, Any]] = {
    403: _response("The actor cannot do this action.", FORBIDDEN)
}
INVALID_CURSOR_RESPONSE: dict[int | str, dict[str, Any]] = {
    400: _response("The cursor is not valid for this list.", INVALID_CURSOR)
}


# Packet 012: the extra error responses of the write routes.
WRITE_RESPONSES: dict[int | str, dict[str, Any]] = {
    **SESSION_REQUIRED_RESPONSE,
    403: _response("The CSRF check failed, or the actor cannot do this action.", FORBIDDEN),
    503: _response("Deadlocks or lock timeouts on every attempt. Retry.", WRITE_CONFLICT_RETRY),
}
INVALID_REFERENCE_RESPONSE: dict[int | str, dict[str, Any]] = {
    422: _response(
        "The body is not valid, or a referenced record is missing, invisible or unusable.",
        INVALID_REFERENCE,
    )
}
REVISION_CONFLICT_RESPONSE: dict[int | str, dict[str, Any]] = {
    409: _response(
        "The expected revisions are stale. `current` holds the record.", REVISION_CONFLICT
    )
}

# Packet 017: the extra error responses of the reorder and the column page.
REORDER_CONFLICT_RESPONSE: dict[int | str, dict[str, Any]] = {
    409: _response(
        "The task left the named column or board, or every named neighbour left. `current` holds"
        " the card.",
        REORDER_CONFLICT,
    )
}
COLUMN_CHANGED_RESPONSE: dict[int | str, dict[str, Any]] = {
    409: _response("The loaded range or the total of the column changed.", COLUMN_CHANGED)
}


def conflict_response(*bodies: dict[str, Any]) -> dict[int | str, dict[str, Any]]:
    """Packet 018: the OpenAPI description of a 409 with the listed problem types."""
    examples = {body["type"]: {"value": body} for body in bodies}
    return {
        409: {
            "description": "The write conflicts with the current state.",
            "content": {MEDIA_TYPE: {"examples": examples}},
        }
    }


# Packet 023 (DEC-43): the move route answers 409 for a stale revision or a task of a retired team
# that leaves Done. Packet 044: also for a drop position whose named neighbours all left the
# destination column, or a drop on a board where the task is not (as the reorder).
MOVE_CONFLICT_RESPONSE: dict[int | str, dict[str, Any]] = {
    409: {
        **conflict_response(REVISION_CONFLICT, TEAM_RETIRED, REORDER_CONFLICT)[409],
        "description": "The expected revisions are stale (`current` holds the record), or the task"
        " leaves Done and its responsible team is retired, or the drop position is not in the"
        " destination column any more (`current` holds the card).",
    }
}


class ConflictError(Exception):
    """Packet 018: the write conflicts with the current state. The answer is the fixed body."""

    def __init__(self, body: dict[str, Any]) -> None:
        super().__init__(body["type"])
        self.body = body


def problem(body: dict[str, Any]) -> JSONResponse:
    return JSONResponse(body, status_code=int(body["status"]), media_type=MEDIA_TYPE)


# Packet 019 (CON-01): a detail edit without `If-Match`, or with a value that is not one strong
# entity tag of digits. The client did not read a revision, so a conflict body does not apply.
IF_MATCH_REQUIRED: dict[str, Any] = {
    "type": "if_match_required",
    "title": "Send If-Match with the detail revision.",
    "status": 428,
}
IF_MATCH_REQUIRED_RESPONSE: dict[int | str, dict[str, Any]] = {
    428: _response("`If-Match` is missing or not valid.", IF_MATCH_REQUIRED)
}


# Packet 077 (spec 065 section b): the comment and project-link preview outcomes.
COMMENT_HIDDEN: dict[str, Any] = {
    "type": "comment_hidden",
    "title": "The comment is hidden.",
    "status": 409,
}
LINK_PREVIEW_CHANGED: dict[str, Any] = {
    "type": "link_preview_changed",
    "title": "What the move publishes changed. Read the preview again.",
    "status": 409,
}
LINK_WITH_DETAIL_CHANGE: dict[str, Any] = {
    "type": "link_with_detail_change",
    "title": "Change the project link without other fields.",
    "status": 422,
}
PREVIEW_TOKEN_REQUIRED: dict[str, Any] = {
    "type": "preview_token_required",
    "title": "Send the preview token of the project-link preview.",
    "status": 428,
}
LINK_RESPONSES: dict[int | str, dict[str, Any]] = {
    409: {
        **conflict_response(REVISION_CONFLICT, LINK_PREVIEW_CHANGED)[409],
        "description": "The expected detail revision is stale (`current` holds the record), or"
        " the preview that the user confirmed changed.",
    },
    422: _response(
        "The body is not valid, or it changes the project link with other fields.",
        LINK_WITH_DETAIL_CHANGE,
    ),
    428: {
        "description": "`If-Match` is missing or not valid, or the preview token is missing.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    "if_match_required": {"value": IF_MATCH_REQUIRED},
                    "preview_token_required": {"value": PREVIEW_TOKEN_REQUIRED},
                }
            }
        },
    },
}


# Packet 084 (spec 065 section f): the field definition outcomes. Packet 163: definitions take
# every record type, and only a CF-10 change of a project or risk/issue field gets
# `record_type_not_available` until values on these records exist (spec 147, I4-15b).
RECORD_TYPE_NOT_AVAILABLE: dict[str, Any] = {
    "type": "record_type_not_available",
    "title": "Custom fields on this record type are not available yet.",
    "status": 422,
}
FIELD_SETTINGS_NOT_VALID: dict[str, Any] = {
    "type": "field_settings_not_valid",
    "title": "The settings or flags are not valid for this field.",
    "status": 422,
}
OPTION_REMOVAL_NOT_ALLOWED: dict[str, Any] = {
    "type": "option_removal_not_allowed",
    "title": "Remove an option with the remove option action.",
    "status": 422,
}
FIELD_LIMIT_REACHED: dict[str, Any] = {
    "type": "field_limit_reached",
    "title": "The limit of active fields is reached.",
    "status": 409,
}
FIELD_NOT_PROMOTABLE: dict[str, Any] = {
    "type": "field_not_promotable",
    "title": "Only an active project custom field can be promoted.",
    "status": 409,
}
AUDIT_FILTER_REQUIRED: dict[str, Any] = {
    "type": "audit_filter_required",
    "title": "Send exactly one of task_id and field_id.",
    "status": 422,
}


def field_key_not_available(key: str) -> dict[str, Any]:
    """AC-25 rule 17 (C): an unknown key, a retired key and a key of another project get the same
    answer. It names the key that the request sent and discloses nothing more."""
    return {
        "type": "field_key_not_available",
        "title": "A field key is not available.",
        "status": 422,
        "key": key,
    }


def field_value_not_valid(key: str, label: str) -> dict[str, Any]:
    """Packet 086 (CF-11, 01 section 12.1, AT-37): one value does not fit its field. Nothing is
    truncated. The answer names the field by its key and label: the actor can read the field."""
    return {
        "type": "field_value_not_valid",
        "title": "A field value is not valid.",
        "status": 422,
        "key": key,
        "label": label,
    }


# Packet 086 (spec 065 section f): the 422 answers of a task write with `custom_values`.
VALUE_INVALID_RESPONSE: dict[int | str, dict[str, Any]] = {
    422: {
        "description": "The body is not valid, or a custom field key or value is not valid.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    body["type"]: {"value": body}
                    for body in (
                        INVALID_REFERENCE,
                        LINK_WITH_DETAIL_CHANGE,
                        field_key_not_available("f_0000aa"),
                        field_value_not_valid("f_0000aa", "Priority"),
                    )
                }
            }
        },
    }
}


# Packet 110 (spec 065 sections f and g, CF-10): the CF-10 outcomes.
FIELD_TYPE_CHANGE_NOT_ALLOWED: dict[str, Any] = {
    "type": "field_type_change_not_allowed",
    "title": "This type change is not allowed. Create a new field for the new type.",
    "status": 422,
}
FIELD_CHANGE_PENDING: dict[str, Any] = {
    "type": "field_change_pending",
    "title": "A change of this field is in progress. Try again when it ends.",
    "status": 409,
}
FIELD_WRITE_RESPONSES: dict[int | str, dict[str, Any]] = {
    409: {
        **conflict_response(
            REVISION_CONFLICT, FIELD_LIMIT_REACHED, FIELD_NOT_PROMOTABLE, FIELD_CHANGE_PENDING
        )[409],
        "description": "The expected revision is stale (`current` holds the field), the active"
        " field limit is reached, the field cannot be promoted, or a change of the field is in"
        " progress (packet 110).",
    },
    422: {
        "description": "The body is not valid for the field.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    body["type"]: {"value": body}
                    for body in (
                        FIELD_SETTINGS_NOT_VALID,
                        OPTION_REMOVAL_NOT_ALLOWED,
                        field_key_not_available("f_0000aa"),
                    )
                }
            }
        },
    },
}
# Packet 094: the 422 answers of `GET /api/v1/people`. A wrong combination of the query
# parameters is the FastAPI `detail` list. Packet 163: every record type is available.
PEOPLE_REQUEST_RESPONSE: dict[int | str, dict[str, Any]] = {
    422: {
        "description": "The query names the record wrongly (`detail` list).",
        "content": {
            "application/json": {"schema": {"$ref": "#/components/schemas/HTTPValidationError"}},
        },
    }
}
AUDIT_FILTER_RESPONSE: dict[int | str, dict[str, Any]] = {
    422: _response("Send exactly one of task_id and field_id.", AUDIT_FILTER_REQUIRED)
}


# Packet 087 (BK-02, spec 065 section e): a bulk batch with a bad item changes nothing. The body
# names the position of each bad item in `task_ids` (from 0) and its reason class only. A hidden
# task and a missing task get the same class (`not_found`), so no body names a hidden record.
BULK_REJECTED_TYPE = "bulk_rejected"
BULK_STALE_TYPE = "bulk_stale"


def bulk_problem(kind: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    """`bulk_rejected` (422): `not_found`, `denied` or `invalid` items. `bulk_stale` (409): items
    whose `change_revision` differs from the preview (DEC-52.7)."""
    if kind == BULK_STALE_TYPE:
        title, status = "A task changed after the preview. Read the preview again.", 409
    else:
        title, status = "An item of the batch cannot change. Nothing changed.", 422
    return {"type": kind, "title": title, "status": status, "items": items}


BULK_RESPONSES: dict[int | str, dict[str, Any]] = {
    409: _response(
        "A task changed after the preview. `items` names each position.",
        bulk_problem(BULK_STALE_TYPE, [{"position": 0, "reason": "stale"}]),
    ),
    422: {
        "description": "The body is not valid, the team is not available, or an item of the"
        " batch cannot change (`items` names each position and its reason class).",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    BULK_REJECTED_TYPE: {
                        "value": bulk_problem(
                            BULK_REJECTED_TYPE, [{"position": 99, "reason": "not_found"}]
                        )
                    },
                    "invalid_reference": {"value": INVALID_REFERENCE},
                }
            }
        },
    },
}


FIELD_CHANGE_RESPONSES: dict[int | str, dict[str, Any]] = {
    409: {
        **conflict_response(FIELD_CHANGE_PENDING)[409],
        "description": "A change of this field is in progress.",
    },
    422: {
        "description": "The type change is not allowed, or the option or its target is not"
        " valid. Packet 163: a field on projects or risks/issues takes no CF-10 change yet.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    body["type"]: {"value": body}
                    for body in (FIELD_TYPE_CHANGE_NOT_ALLOWED, RECORD_TYPE_NOT_AVAILABLE)
                }
            }
        },
    },
}


# Packet 150 (spec 150, PR-02): the stored and the new dates of a project edit together put the
# target before the start.
PROJECT_DATES_NOT_VALID: dict[str, Any] = {
    "type": "project_dates_not_valid",
    "title": "The target date cannot be before the start date.",
    "status": 422,
}
PROJECT_EDIT_RESPONSES: dict[int | str, dict[str, Any]] = {
    **REVISION_CONFLICT_RESPONSE,
    422: {
        "description": "The body is not valid (`detail` list), or the target date is before the"
        " start date.",
        "content": {
            MEDIA_TYPE: {"example": PROJECT_DATES_NOT_VALID},
            # A route-level 422 replaces the generated entry, so the route names it again.
            "application/json": {"schema": {"$ref": "#/components/schemas/HTTPValidationError"}},
        },
    },
    **IF_MATCH_REQUIRED_RESPONSE,
}


# Packet 154 (spec 147 section g): Not rated on a project that is Not rated changes nothing.
RAG_UNCHANGED: dict[str, Any] = {
    "type": "rag_unchanged",
    "title": "The project is already Not rated.",
    "status": 422,
}
RAG_RESPONSES: dict[int | str, dict[str, Any]] = {
    **REVISION_CONFLICT_RESPONSE,
    422: {
        "description": "The body is not valid (`detail` list), or the body returns a project"
        " that is Not rated to Not rated.",
        "content": {
            MEDIA_TYPE: {"example": RAG_UNCHANGED},
            # A route-level 422 replaces the generated entry, so the route names it again.
            "application/json": {"schema": {"$ref": "#/components/schemas/HTTPValidationError"}},
        },
    },
    **IF_MATCH_REQUIRED_RESPONSE,
}


# Packet 155 (spec 147 section c, PUB-01): the state of a progress update does not allow the
# write. Administrators only: for another reader a withdrawn update does not exist (404).
UPDATE_WITHDRAWN: dict[str, Any] = {
    "type": "update_withdrawn",
    "title": "The progress update is withdrawn.",
    "status": 409,
}
UPDATE_NOT_WITHDRAWN: dict[str, Any] = {
    "type": "update_not_withdrawn",
    "title": "The progress update is not withdrawn.",
    "status": 409,
}
UPDATE_WRITE_RESPONSES: dict[int | str, dict[str, Any]] = {
    409: {
        **conflict_response(REVISION_CONFLICT, UPDATE_WITHDRAWN)[409],
        "description": "The expected revision is stale (`current` holds the update), or the"
        " update is withdrawn.",
    },
    **IF_MATCH_REQUIRED_RESPONSE,
}


# Packet 157 (spec 147 section e): an archive of an archived task, or a restore of a task that is
# not archived, changes nothing. 422, as `rag_unchanged` (packet 154).
TASK_ALREADY_ARCHIVED: dict[str, Any] = {
    "type": "task_already_archived",
    "title": "The task is already archived.",
    "status": 422,
}
TASK_NOT_ARCHIVED: dict[str, Any] = {
    "type": "task_not_archived",
    "title": "The task is not archived.",
    "status": 422,
}
ARCHIVE_RESPONSES: dict[int | str, dict[str, Any]] = {
    **REVISION_CONFLICT_RESPONSE,
    422: {
        "description": "The archive of an archived task, or the restore of a task that is not"
        " archived.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    "task_already_archived": {"value": TASK_ALREADY_ARCHIVED},
                    "task_not_archived": {"value": TASK_NOT_ARCHIVED},
                }
            }
        },
    },
    **IF_MATCH_REQUIRED_RESPONSE,
}


# Packet 166 (spec 147 section e): the archive of an archived project, or the restore of a project
# that is not archived, changes nothing. 422, as the task archive of packet 157.
PROJECT_ALREADY_ARCHIVED: dict[str, Any] = {
    "type": "project_already_archived",
    "title": "The project is already archived.",
    "status": 422,
}
PROJECT_NOT_ARCHIVED: dict[str, Any] = {
    "type": "project_not_archived",
    "title": "The project is not archived.",
    "status": 422,
}
PROJECT_ARCHIVE_RESPONSES: dict[int | str, dict[str, Any]] = {
    **REVISION_CONFLICT_RESPONSE,
    422: {
        "description": "The archive of an archived project, or the restore of a project that is"
        " not archived.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    "project_already_archived": {"value": PROJECT_ALREADY_ARCHIVED},
                    "project_not_archived": {"value": PROJECT_NOT_ARCHIVED},
                }
            }
        },
    },
    **IF_MATCH_REQUIRED_RESPONSE,
}


# Packet 159 (spec 147 section b, Decision 2): a risk/issue PATCH names PUB-01 text fields and
# managed fields together. A correction then never carries a managed edit.
CORRECTION_WITH_MANAGED_EDIT: dict[str, Any] = {
    "type": "correction_with_managed_edit",
    "title": "Correct the text without other fields.",
    "status": 422,
}
# Packet 159 (PUB-01): the state of a risk/issue does not allow the write. Administrators only:
# for another reader a withdrawn risk/issue does not exist (404).
RISK_ISSUE_WITHDRAWN: dict[str, Any] = {
    "type": "risk_issue_withdrawn",
    "title": "The risk or issue is withdrawn.",
    "status": 409,
}
RISK_ISSUE_NOT_WITHDRAWN: dict[str, Any] = {
    "type": "risk_issue_not_withdrawn",
    "title": "The risk or issue is not withdrawn.",
    "status": 409,
}
RISK_ISSUE_WRITE_RESPONSES: dict[int | str, dict[str, Any]] = {
    409: {
        **conflict_response(REVISION_CONFLICT, RISK_ISSUE_WITHDRAWN)[409],
        "description": "The expected revision is stale (`current` holds the risk or issue), or"
        " the risk or issue is withdrawn.",
    },
    **IF_MATCH_REQUIRED_RESPONSE,
}
RISK_ISSUE_PATCH_RESPONSES: dict[int | str, dict[str, Any]] = {
    **RISK_ISSUE_WRITE_RESPONSES,
    422: {
        "description": "The body is not valid (`detail` list), it names text fields and managed"
        " fields together, or the responsible person is not a candidate.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    "correction_with_managed_edit": {"value": CORRECTION_WITH_MANAGED_EDIT},
                    "invalid_reference": {"value": INVALID_REFERENCE},
                }
            },
            # A route-level 422 replaces the generated entry, so the route names it again.
            "application/json": {"schema": {"$ref": "#/components/schemas/HTTPValidationError"}},
        },
    },
}


# Packet 158 (spec 147 section d): the unique grant indexes already hold this grantee.
GRANT_EXISTS: dict[str, Any] = {
    "type": "grant_exists",
    "title": "The project already has a grant to this user or team.",
    "status": 409,
}
GRANT_RESPONSES: dict[int | str, dict[str, Any]] = {
    **INVALID_REFERENCE_RESPONSE,
    **conflict_response(TEAM_RETIRED, GRANT_EXISTS),
}
VISIBILITY_RESPONSES: dict[int | str, dict[str, Any]] = {
    **REVISION_CONFLICT_RESPONSE,
    **IF_MATCH_REQUIRED_RESPONSE,
}


# Packet 165 (spec 147 section d): an owner transfer that names the current owner.
OWNER_UNCHANGED: dict[str, Any] = {
    "type": "owner_unchanged",
    "title": "The user is the owner of the project.",
    "status": 422,
}
OWNER_RESPONSES: dict[int | str, dict[str, Any]] = {
    **VISIBILITY_RESPONSES,
    422: {
        "description": "The body is not valid (`detail` list), the user is not an enabled"
        " Contributor or administrator, or the user is the owner of the project.",
        "content": {
            MEDIA_TYPE: {
                "examples": {
                    "invalid_reference": {"value": INVALID_REFERENCE},
                    "owner_unchanged": {"value": OWNER_UNCHANGED},
                }
            },
            # A route-level 422 replaces the generated entry, so the route names it again.
            "application/json": {"schema": {"$ref": "#/components/schemas/HTTPValidationError"}},
        },
    },
}
