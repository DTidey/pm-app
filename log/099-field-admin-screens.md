# Packet 099: field administration screens

## 2026-12-24: where "Project fields" lives
- The section is a closed Collapsible on the project board. It mounts its content only when open.
- Round 2 replaces the first visibility rule. Refer to the round 2 entry.

## 2026-12-24: the palette
- The API has the palette (`OptionColour`, packet 084). The theme had no token for it.
- `theme.css` gets one text token and one soft token for each name. The pytest check needs 4.5:1 for each pair and for the text on the card surface.
- `badge.tsx` gets nine variants, so the screens reuse Badge. `tests/test_design_tokens.py` registers the token names.

## 2026-12-24: refusals next to the control
- `api.ts` returned `failed` for every 422 problem body except `invalid_reference`. The field routes answer `field_settings_not_valid`, `option_removal_not_allowed`, `record_type_not_available` and `field_key_not_available`.
- The new kind `field-refused` covers these four types only, so the other screens keep their behaviour.
- `field_settings_not_valid` names no setting. The form checks what it sent against the packet 084 limits and names the option count, the option label or the unit. Else it shows a general message. The check runs only after a refusal, so the server stays the authority.
- No input has `maxlength`, so the browser never cuts a value (01 section 12.1).

## 2026-12-24: the edit body
- The edit sends only the changed attributes. A body that names `contributors_only` takes the disclosure revision lock (AC-25 rule 20), so an unchanged flag stays out of the body.
- Select options are one key: the list replaces the stored list. The form keeps each saved option with its ID and offers no Remove for it (CF-10, I3-19).

## 2026-12-24: flags
- "Required when created" never applies to tasks (CF-05, DEC-52.11). The server refuses it, so the form does not offer it.
- "Show on cards" is an organisation field flag only (CF-06). A project field shows the project card choice in the Flags column instead.
- "Contributors only" and "Show in summary" stay in the form, because CF-04 lets the defining authority set them. The first has no read effect on task fields (AC-25 rule 8).

## 2026-12-24: round 2, who sees "Project fields"
- The review asked for the control for the owner and administrators only (spec 065, brief item 2).
- The board answer has no owner. The existing read `GET /api/v1/projects/{id}` (packet 012) has it, so no API change is necessary.
- `useFieldAuthority()` reads it once on mount, for a Contributor on a project board only. An administrator needs no read. A viewer gets none.
- A failed or malformed answer shows no control. The board read reports a session end, so the hint read reports nothing.
- The read changes the request sequence on every Contributor project board.
  - `testSupport.ts` answers an unstubbed project read with the test owner, as it answers the unread count (packet 031).
  - Seven tests pin the exact sequence or count of project reads. Each one now counts or filters the owner read. Their assertions on the board queue stay.
- `ProjectFields.tsx` keeps its own owner check as a second guard.

## 2026-12-24: round 2, promotion refusals
- A promotion creates an organisation field. The server checks the organisation limit (`service.py`, `_organisation_set`) and administrator authority.
- The dialog passed the project tier to the message function, so a `409 field_limit_reached` named the project limit of 30.
- `promotionFailureMessage()` now names the organisation limit, a promotion 403 and a stale preview. The preview read uses it too.
- Check of the other actions: create, edit, retire and restore check the tier of the field. The card choices check the project. Each one passes the right tier.

## 2026-12-24: round 2, function length
- `FieldManager`, `FieldForm` and `CardFieldsForm` were longer than 50 lines. Each one now has a state hook, and `FieldManager` has an `OpenPanels` sub-component.
- A script checked every top-level function of the packet files. None is longer than 50 lines.
- `Board()` and the App route function were longer than 50 lines before this packet. The packet adds one line to each and does not split them (surgical change).
