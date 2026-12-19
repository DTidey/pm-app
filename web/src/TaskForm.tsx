// Packet 013: Create task on a project board (KX-06, AC-06). The project context is fixed.
// Packet 045 (KX-06): optional multiple assignees, and the owner, team and visibility notes
// before save.
import { type FormEvent, useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import { type ApiResult, type Interaction, type SessionHandle, currentSession, isCurrentSession } from "./api";
import { type Person, createTask, listEligiblePeople } from "./boardApi";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";
import { type ProjectSummary, getProject } from "./projectsApi";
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
  // Packet 051 round 3: the session of the write. The board reloads only while it is current.
  onCreated: (task: CreatedTask, session: SessionHandle | null) => void;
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
// confirmed. A successful list removes every absent person from the choice itself. Any other
// failure keeps the last successful list, so no unconfirmed ID comes back.
// Review round 3 (AC-29): an access loss (not found, forbidden) of the project read OR the people
// read clears the list and the choice. No list shows again until a successful people read that
// follows a successful project read.
interface Assignees {
  people: ApiResult<Person[]> | null;
  project: ApiResult<ProjectSummary> | null;
  confirmed: Person[] | null;
  chosen: Person[];
  // After an access loss: "lost" until the project answers ok, then "project-ok" until the people
  // answer ok. Null when no access loss blocks the list.
  blocked: "lost" | "project-ok" | null;
}

const NO_ASSIGNEES: Assignees = { people: null, project: null, confirmed: null, chosen: [], blocked: null };

function accessLost(answer: ApiResult<unknown> | null): boolean {
  return answer?.kind === "not-found" || answer?.kind === "forbidden";
}

function afterAnswers(
  state: Assignees,
  people: ApiResult<Person[]> | null,
  project: ApiResult<ProjectSummary> | null,
): Assignees {
  const next = { ...state, people, project };
  const newPeople = people !== state.people;
  if ((project !== state.project && accessLost(project)) || (newPeople && accessLost(people))) {
    return { ...next, confirmed: null, chosen: [], blocked: "lost" };
  }
  if (project !== state.project && project?.kind === "ok" && next.blocked === "lost") {
    next.blocked = "project-ok";
  }
  if (newPeople && people?.kind === "ok" && next.blocked !== "lost") {
    return { ...next, confirmed: people.data, chosen: confirmedBy(next.chosen, people.data), blocked: null };
  }
  return next;
}

// Review round 3: the fields that the notes show. A queued create goes out only when they did
// not change since the user pressed Create.
function notesKey(project: ProjectSummary | null, team: Team | undefined): string | null {
  if (project === null) {
    return null;
  }
  const { name, owner, visibility } = project;
  return JSON.stringify([name, owner.id, owner.name, visibility, team?.name ?? null]);
}

const NOTES_CHANGED = { kind: "notes-changed" } as const;
const NOTES_CHANGED_MESSAGE = "The notes changed. Read them and create again.";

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
  const [picked, setPicked] = useState<Assignees>(NO_ASSIGNEES);
  if (picked.people !== peopleData.result || picked.project !== projectData.result) {
    // React: adjust state when an input changes
    setPicked(afterAnswers(picked, peopleData.result, projectData.result));
  }
  // Review round 3: after an access loss, a successful project read asks for the people again.
  const reloadPeople = peopleData.reload;
  useEffect(() => {
    if (picked.blocked === "project-ok") {
      void reloadPeople("background");
    }
  }, [picked.blocked, reloadPeople]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [chosenTeam, setChosenTeam] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);

  const teams = teamsData.result?.kind === "ok" ? teamsData.result.data : [];
  const teamId = selectedTeam(teams, chosenTeam);
  const blocked = picked.blocked !== null;
  const people = !blocked && peopleData.result?.kind === "ok" ? peopleData.result.data : null;
  const assignees = blocked || picked.confirmed === null ? [] : confirmedBy(picked.chosen, picked.confirmed);
  const project = projectData.result?.kind === "ok" ? projectData.result.data : null;
  const team = teams.find((item) => item.id === teamId);
  // Review round 3 (AC-29 queued update): a create that waits in the board queue reads the values
  // that are current when it starts, as it reads the token.
  const current = useRef({ teamId, assignees, notes: notesKey(project, team) });
  useLayoutEffect(() => {
    current.current = { teamId, assignees, notes: notesKey(project, team) };
  });

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current) {
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    const shown = notesKey(project, team); // the notes that the user saw when pressing Create
    // Packet 051 round 3: the session of the write, set when the write starts.
    let session: SessionHandle | null = null;
    const work = (): Promise<ApiResult<unknown> | typeof NOTES_CHANGED> => {
      session = currentSession();
      const now = current.current;
      // The notes changed, or the project read lost access, while the create waited: send nothing.
      if (now.notes === null || now.notes !== shown) {
        return Promise.resolve(NOTES_CHANGED);
      }
      const body = {
        title,
        project_id: projectId,
        ...(description !== "" && { description }),
        ...(now.teamId !== "" && { team_id: now.teamId }),
        ...(now.assignees.length > 0 && { assignee_ids: now.assignees.map((person) => person.id) }),
      };
      return createTask(body, token.current);
    };
    const result = await (run ?? direct)(work);
    if (result === null) {
      return; // the board closed: no request went out, or its answer arrived after the close
    }
    pendingRef.current = false;
    setPending(false);
    if (result.kind === "notes-changed") {
      setErrors({ [FORM_LEVEL]: [NOTES_CHANGED_MESSAGE] });
    } else if (result.kind === "ok") {
      onCreated(result.data as CreatedTask, session);
    } else if (result.kind === "signed-out") {
      onSignedOut();
    } else if (result.kind === "invalid") {
      setErrors(fieldErrors(result.items, FIELDS));
    } else {
      setErrors({ [FORM_LEVEL]: [messageOf(result)] });
      if (result.kind === "invalid-reference" && isCurrentSession(session)) {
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
        <Input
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
        <Textarea
          id="task-description"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          {...describedBy("task-description-error", errors.description)}
        />
        <FieldError id="task-description-error" messages={errors.description} />
      </div>
      <div className="field">
        <label htmlFor="task-team">Responsible team</label>
        <NativeSelect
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
        </NativeSelect>
        <FieldError id="task-team-error" messages={errors.team_id} />
        {teamsData.result !== null && teamsData.result.kind !== "ok" && (
          <p role="alert">The teams could not be loaded.</p>
        )}
      </div>
      <TaskAssigneePicker
        people={people}
        failed={!blocked && peopleData.result !== null && peopleData.result.kind !== "ok"}
        chosen={assignees}
        disabled={pending}
        errors={errors.assignee_ids}
        onChange={(chosen) => setPicked((state) => ({ ...state, chosen }))}
      />
      {project !== null && <TaskCreateNotes project={project} team={team ?? null} />}
      {projectData.result !== null && projectData.result.kind !== "ok" && (
        <div className="actions">
          <p role="alert">The owner and visibility notes failed to load. Create waits for them.</p>
          <Button variant="outline" type="button" onClick={() => void projectData.reload("user")}>
            Try again
          </Button>
        </div>
      )}
      <div className="actions">
        {/* KX-06: the notes show before the user saves, so Create waits for them. */}
        <Button type="submit" disabled={pending || project === null}>
          Create
        </Button>
        {/* Round 2: a pending create keeps its form, so a late answer cannot close a newer one. */}
        <Button variant="outline" type="button" onClick={onCancel} disabled={pending}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
