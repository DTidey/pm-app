// Packet 018: Create team and Edit team (AC-16). The server checks every value.
import { type FormEvent, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

import { type AdminTeam, createTeam, updateTeam } from "./adminApi";
import { conflictMessage, failureMessage } from "./adminMessages";
import { type OnSignedOut, type ApiResult, type SessionHandle, currentSession } from "./api";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";

const FIELDS = ["name", "description"];

interface TeamFormProps {
  csrfToken: string;
  // Edit mode when a team is given, else create mode.
  team?: AdminTeam;
  // Packet 051 round 3: the session of the write. The screen reloads only while it is current.
  onSaved: (team: AdminTeam, session: SessionHandle | null) => void;
  onCancel: () => void;
  onSignedOut: OnSignedOut;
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
    const session = currentSession();
    const result = await send();
    pendingRef.current = false;
    setPending(false);
    onPendingChange(false);
    if (result.kind === "ok") {
      onSaved(result.data, session);
      return;
    }
    // adminRequest() already reported a 401 or 403 to the rule (round 5).
    if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else {
      setErrors(errorsOf(result));
    }
  };

  return (
    <form className="panel" aria-labelledby={`${prefix}-heading`} onSubmit={submit} noValidate>
      <h3 id={`${prefix}-heading`}>{title}</h3>
      <FieldError id={`${prefix}-error`} messages={errors[FORM_LEVEL]} />
      <div className="field">
        <label htmlFor={`${prefix}-name`}>Name</label>
        <Input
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
        <Textarea
          id={`${prefix}-description`}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          {...describedBy(`${prefix}-description-error`, errors.description)}
        />
        <FieldError id={`${prefix}-description-error`} messages={errors.description} />
      </div>
      <div className="actions">
        <Button type="submit" disabled={pending}>
          {team === undefined ? "Create" : "Save"}
        </Button>
        <Button variant="outline" type="button" onClick={onCancel} disabled={pending}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
