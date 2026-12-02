# <Title>

**Spec file:** `docs/specs/<nnn>-<slug>.md`  
**Spec slug:** <short-slug>  
**Status:** Draft | In Progress | Done  
**Owner:** <name/handle>  
**Date:** <YYYY-MM-DD>

## Problem statement
- What is the user trying to achieve?
- Why does it matter?

## Requirements covered
List every requirement ID that this packet implements. The requirement documents are the source of truth. This packet must not contradict them.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| <for example WM-03> | <C, P or O> | <for example docs/requirements/01-work-management.md> | <the part that this packet implements> |

## Scope
In scope:
- ...

Out of scope / non-goals:
- ...

## Assumptions
- ...

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `...`
- CLI entry points (if any):
  - `...`

### Inputs / outputs
- Inputs:
- Outputs:
- Error handling:
  - What exceptions or error types?
  - What messages?

### Examples
```python
# Example usage
```

## Acceptance criteria
- AC1: ...
- AC2: ...
- AC3: ...

## Security considerations
- Auth/authz impact:
- Input handling or injection risk:
- Secrets or credential handling:
- Data exposure or privacy impact:
- File system access impact:
- Network or external service impact:
- Dependency or supply-chain impact:
- Security notes for reviewers/testers:

## Edge cases
- ...

## Test guidance
- AC1 -> <test name(s)>
- AC2 -> <test name(s)>
- AC3 -> <test name(s)>

## Decision log
- <YYYY-MM-DD>: <decision and reason>
