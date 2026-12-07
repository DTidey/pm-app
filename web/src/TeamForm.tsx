// Packet 018: Create team and Edit team (AC-16). The server checks every value.
import { type FormEvent, useRef, useState } from "react";

import { type AdminTeam, createTeam, updateTeam } from "./adminApi";
import { conflictMessage, failureMessage } from "./adminMessages";
import { reportSession } from "./adminSession";
import type { ApiResult } from "./api";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";

const FIELDS = ["name", "description"];

interface TeamFormProps {
  csrfToken: string;
  // Edit mode when a team is given, else create mode.
  team?: AdminTeam;
  onSaved: (team: AdminTeam) => void;
  onCancel: () => void;
  onSignedOut: () => void;
  // Round 3: a 403 makes the App re-read /me (AC13).
  onSessionChanged: () => void;
  // Round 2: the parent disables its panel controls while a save is pending.
  onPendingChange: (pending: boolean) => void;
}

function errorsOf(result: Exclude<ApiResult<AdminTeam>, { kind: "ok" }>): FieldErrors {
  if (result.kind === "invalid") {
    return fieldErrors(result.items, FIELDS);
  }
  if (result.kind === "conflict" && result.problem === "team_name_taken") {
    return { name: [conflictMessage(result.problem)] };
  }
  return { [FORM_LEVEL]: [failureMessage(result)] };
}

export function TeamForm({
  csrfToken,
  team,
  onSaved,
  onCancel,
  onSignedOut,
  onSessionChanged,
  onPendingChange,
}: TeamFormProps) {
  const [name, setName] = useState(team?.name ?? "");
  const [description, setDescription] = useState(team?.description ?? "");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const title = team === undefined ? "Create team" : `Edit team ${team.name}`;
  const prefix = team === undefined ? "team-create" : "team-edit";

  const send = () => {
    if (team === undefined) {
      return createTeam(description === "" ? { name } : { name, description }, csrfToken);
    }
    // An empty description clears it.
    return updateTeam(team.id, { name, description: description === "" ? null : description }, csrfToken);
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current) {
      return;
    }
    pendingRef.current = true;
    setPending(true);
    onPendingChange(true);
    setErrors({});
    const result = await send();
    pendingRef.current = false;
    setPending(false);
    onPendingChange(false);
    if (result.kind === "ok") {
      onSaved(result.data);
      return;
    }
    // Round 3: a 401 ends the session, and a 403 re-reads /me, as for every admin request.
    reportSession(result, { onSignedOut, onSessionChanged });
    if (result.kind !== "signed-out") {
      setErrors(errorsOf(result));
    }
  };

  return (
    <form className="panel" aria-labelledby={`${prefix}-heading`} onSubmit={submit} noValidate>
      <h3 id={`${prefix}-heading`}>{title}</h3>
      <FieldError id={`${prefix}-error`} messages={errors[FORM_LEVEL]} />
      <div className="field">
        <label htmlFor={`${prefix}-name`}>Name</label>
        <input
          id={`${prefix}-name`}
          value={name}
          required
          onChange={(e) => setName(e.target.value)}
          {...describedBy(`${prefix}-name-error`, errors.name)}
        />
        <FieldError id={`${prefix}-name-error`} messages={errors.name} />
      </div>
      <div className="field">
        <label htmlFor={`${prefix}-description`}>Description (optional)</label>
        <textarea
          id={`${prefix}-description`}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          {...describedBy(`${prefix}-description-error`, errors.description)}
        />
        <FieldError id={`${prefix}-description-error`} messages={errors.description} />
      </div>
      <div className="actions">
        <button type="submit" disabled={pending}>
          {team === undefined ? "Create" : "Save"}
        </button>
        <button type="button" onClick={onCancel} disabled={pending}>
          Cancel
        </button>
      </div>
    </form>
  );
}
