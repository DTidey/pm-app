// Packet 013: Create task on a project board (KX-06, AC-06). The project context is fixed.
import { type FormEvent, useLayoutEffect, useRef, useState } from "react";

import type { ApiResult } from "./api";
import { createTask } from "./boardApi";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";
import { type Team, listUsableTeams } from "./teamsApi";
import { useApiData } from "./useApiData";

const FIELDS = ["title", "description", "team_id"];

export interface CreatedTask {
  display_id: string;
}

interface TaskFormProps {
  projectId: string;
  csrfToken: string;
  // Packet 017: the guarded board queue. The create waits for other board requests and they wait
  // for it. Review round 6: it resolves to null when the board closed before or during the create.
  run?: <T>(work: () => Promise<T>) => Promise<T | null>;
  onCreated: (task: CreatedTask) => void;
  onCancel: () => void;
  onSignedOut: () => void;
}

// KX-06: preselect a team only when exactly one choice exists. A chosen team that the reloaded
// list no longer holds is dropped, so the form never sends it.
function selectedTeam(teams: Team[], chosen: string): string {
  if (teams.some((team) => team.id === chosen)) {
    return chosen;
  }
  return teams.length === 1 ? teams[0].id : "";
}

function messageOf(result: ApiResult<unknown>): string {
  switch (result.kind) {
    case "invalid-reference":
      return "The team or the project is not available. The team list is reloaded.";
    case "forbidden":
      return "You cannot create a task in this project.";
    default:
      return "The request failed. Try again.";
  }
}

const direct = <T,>(work: () => Promise<T>): Promise<T | null> => work();

export function TaskForm(props: TaskFormProps) {
  const { projectId, csrfToken, run, onCreated, onCancel, onSignedOut } = props;
  // Packet 017 review round 5: the create can wait in the board queue, and a focus check can rotate
  // the token meanwhile. The create reads the token when it starts.
  const token = useRef(csrfToken);
  useLayoutEffect(() => {
    token.current = csrfToken;
  });
  const teamsData = useApiData(listUsableTeams, onSignedOut);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [chosenTeam, setChosenTeam] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);

  const teams = teamsData.result?.kind === "ok" ? teamsData.result.data : [];
  const teamId = selectedTeam(teams, chosenTeam);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current) {
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    const body = {
      title,
      project_id: projectId,
      ...(description !== "" && { description }),
      ...(teamId !== "" && { team_id: teamId }),
    };
    const result = await (run ?? direct)(() => createTask(body, token.current));
    if (result === null) {
      return; // the board closed: no request went out, or its answer arrived after the close
    }
    pendingRef.current = false;
    setPending(false);
    if (result.kind === "ok") {
      onCreated(result.data as CreatedTask);
    } else if (result.kind === "signed-out") {
      onSignedOut();
    } else if (result.kind === "invalid") {
      setErrors(fieldErrors(result.items, FIELDS));
    } else {
      setErrors({ [FORM_LEVEL]: [messageOf(result)] });
      if (result.kind === "invalid-reference") {
        void teamsData.reload("background");
      }
    }
  };

  return (
    <form className="panel" aria-labelledby="task-form-heading" onSubmit={submit} noValidate>
      <h3 id="task-form-heading">Create task</h3>
      <FieldError id="task-form-error" messages={errors[FORM_LEVEL]} />
      <div className="field">
        <label htmlFor="task-title">Title</label>
        <input
          id="task-title"
          value={title}
          required
          onChange={(e) => setTitle(e.target.value)}
          {...describedBy("task-title-error", errors.title)}
        />
        <FieldError id="task-title-error" messages={errors.title} />
      </div>
      <div className="field">
        <label htmlFor="task-description">Description (optional)</label>
        <textarea
          id="task-description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          {...describedBy("task-description-error", errors.description)}
        />
        <FieldError id="task-description-error" messages={errors.description} />
      </div>
      <div className="field">
        <label htmlFor="task-team">Responsible team</label>
        <select
          id="task-team"
          value={teamId}
          required
          onChange={(e) => setChosenTeam(e.target.value)}
          {...describedBy("task-team-error", errors.team_id)}
        >
          {teams.length !== 1 && <option value="">Choose a team</option>}
          {teams.map((team) => (
            <option key={team.id} value={team.id}>
              {team.name}
            </option>
          ))}
        </select>
        <FieldError id="task-team-error" messages={errors.team_id} />
        {teamsData.result !== null && teamsData.result.kind !== "ok" && (
          <p role="alert">The teams could not be loaded.</p>
        )}
      </div>
      <div className="actions">
        <button type="submit" disabled={pending}>
          Create
        </button>
        {/* Round 2: a pending create keeps its form, so a late answer cannot close a newer one. */}
        <button type="button" onClick={onCancel} disabled={pending}>
          Cancel
        </button>
      </div>
    </form>
  );
}
