// Packet 013: Create task on a project board (KX-06, AC-06). The project context is fixed.
// Packet 045 (KX-06): optional multiple assignees, and the owner, team and visibility notes
// before save.
import { type FormEvent, useCallback, useLayoutEffect, useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";
import { type Person, createTask, listEligiblePeople } from "./boardApi";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";
import { getProject } from "./projectsApi";
import { TaskAssigneePicker } from "./TaskAssigneePicker";
import { TaskCreateNotes } from "./TaskCreateNotes";
import { type Team, listUsableTeams } from "./teamsApi";
import { useApiData } from "./useApiData";

const FIELDS = ["title", "description", "team_id", "assignee_ids"];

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

// Packet 045: the chosen people that a list confirms, with the names of that list.
function confirmedBy(chosen: Person[], people: Person[]): Person[] {
  const eligible = new Map(people.map((person) => [person.id, person]));
  return chosen.flatMap((person) => eligible.get(person.id) ?? []);
}

// Packet 045 review round 2: the form shows and sends only people that the last successful list
// confirmed. A successful list removes every absent person from the choice itself. An access
// loss (not found, forbidden) clears the choice and the list. Any other failure keeps the last
// successful list, so no unconfirmed ID comes back.
interface Assignees {
  answer: ApiResult<Person[]> | null;
  confirmed: Person[] | null;
  chosen: Person[];
}

function afterAnswer(state: Assignees, answer: ApiResult<Person[]> | null): Assignees {
  if (answer?.kind === "ok") {
    return { answer, confirmed: answer.data, chosen: confirmedBy(state.chosen, answer.data) };
  }
  if (answer?.kind === "not-found" || answer?.kind === "forbidden") {
    return { answer, confirmed: null, chosen: [] };
  }
  return { ...state, answer };
}

function messageOf(result: ApiResult<unknown>): string {
  switch (result.kind) {
    case "invalid-reference":
      return "The team, the project or a chosen person is not available. The lists are reloaded.";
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
  const loadPeople = useCallback((i: Interaction) => listEligiblePeople(projectId, i), [projectId]);
  const peopleData = useApiData(loadPeople, onSignedOut);
  const loadProject = useCallback((i: Interaction) => getProject(projectId, i), [projectId]);
  const projectData = useApiData(loadProject, onSignedOut);
  const [picked, setPicked] = useState<Assignees>({ answer: null, confirmed: null, chosen: [] });
  if (picked.answer !== peopleData.result) {
    setPicked(afterAnswer(picked, peopleData.result)); // React: adjust state when an input changes
  }
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [chosenTeam, setChosenTeam] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);

  const teams = teamsData.result?.kind === "ok" ? teamsData.result.data : [];
  const teamId = selectedTeam(teams, chosenTeam);
  const people = peopleData.result?.kind === "ok" ? peopleData.result.data : null;
  const assignees = picked.confirmed === null ? [] : confirmedBy(picked.chosen, picked.confirmed);
  const project = projectData.result?.kind === "ok" ? projectData.result.data : null;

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
      ...(assignees.length > 0 && { assignee_ids: assignees.map((person) => person.id) }),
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
        void peopleData.reload("background");
        void projectData.reload("background");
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
      <TaskAssigneePicker
        people={people}
        failed={peopleData.result !== null && peopleData.result.kind !== "ok"}
        chosen={assignees}
        disabled={pending}
        errors={errors.assignee_ids}
        onChange={(chosen) => setPicked((state) => ({ ...state, chosen }))}
      />
      {project !== null && <TaskCreateNotes project={project} team={teams.find((team) => team.id === teamId) ?? null} />}
      {projectData.result !== null && projectData.result.kind !== "ok" && (
        <div className="actions">
          <p role="alert">The owner and visibility notes failed to load. Create waits for them.</p>
          <button type="button" onClick={() => void projectData.reload("user")}>
            Try again
          </button>
        </div>
      )}
      <div className="actions">
        {/* KX-06: the notes show before the user saves, so Create waits for them. */}
        <button type="submit" disabled={pending || project === null}>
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
