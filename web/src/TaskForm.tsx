// Packet 013: Create task on a project board (KX-06, AC-06). The project context is fixed.
// Packet 045 (KX-06): optional multiple assignees, and the owner, team and visibility notes
// before save.
// Packet 076 (KX-06): Create task on a team board. The form preselects that team and requires a
// Project or Operational choice. The projects are those where the actor can create a task (AC-06,
// LIF-01, LIF-02). Operational is a choice only for a team whose board the actor can open, that
// is a member or an administrator (AC-17). The server checks the create again.
// Packet 100 (DEC-52.11): the "More fields" section, closed by default (MoreFields.tsx). A value
// refusal shows next to its field, and the section opens.
import { type FormEvent, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import { type OnSignedOut, type ApiResult, type Interaction, type SessionHandle, currentSession, isCurrentSession } from "./api";
import {
  type Person,
  type TaskCreateBody,
  createTask,
  listEligiblePeople,
  listTeamBoards,
  listTeamPeople,
} from "./boardApi";
import { FORM_LEVEL, type FieldErrors, fieldErrors } from "./fieldErrors";
import { FieldError, describedBy } from "./FieldError";
import type { Draft } from "./customFields";
import {
  type CreateRecord,
  type Drafts,
  FIELDS_FAILED,
  FIELDS_LOADING,
  MoreFields,
  createRefusal,
  createValues,
  holdsCreate,
  useCreateFields,
} from "./MoreFields";
import { type ProjectSummary, getProject, listCreatableProjects } from "./projectsApi";
import { TaskAssigneePicker } from "./TaskAssigneePicker";
import { OperationalNotes, TaskCreateNotes } from "./TaskCreateNotes";
import { type Team, listUsableTeams } from "./teamsApi";
import { useApiData } from "./useApiData";

const FIELDS = ["title", "description", "team_id", "assignee_ids"];
// Packet 076: on a team board, the Project or Operational choice also takes field errors.
const TEAM_FIELDS = [...FIELDS, "project_id"];
const OPERATIONAL = "operational";
const ORIGIN_REQUIRED = "Choose a project or Operational.";
const TEAM_REQUIRED = "Choose a team.";

export interface CreatedTask {
  display_id: string;
}

// Packet 076: a project board fixes the project. A team board preselects its team.
type FormContext = { projectId: string; teamId?: undefined } | { teamId: string; projectId?: undefined };

type TaskFormProps = FormContext & {
  csrfToken: string;
  // Packet 076 round 4: a team board adds 1 at each Refresh, so the form reads its lists again.
  refresh?: number;
  // Packet 017: the guarded board queue. The create waits for other board requests and they wait
  // for it. Review round 6: it resolves to null when the board closed before or during the create.
  run?: <T>(work: () => Promise<T>) => Promise<T | null>;
  // Packet 051 round 3: the session of the write. The board reloads only while it is current.
  onCreated: (task: CreatedTask, session: SessionHandle | null) => void;
  onCancel: () => void;
  onSignedOut: OnSignedOut;
  // Packet 076 round 6 (AT-41): the people read of the board team denied access, so the actor lost
  // this board. The board then applies its denial, as for a denied board read.
  onBoardDenied?: () => void;
};

// KX-06: preselect a team only when exactly one choice exists. A chosen team that the reloaded
// list no longer holds is dropped, so the form never sends it. Packet 076 round 4: after a drop,
// no single team is preselected, so the form never puts another team in its place.
function selectedTeam(teams: Team[], chosen: string, single = true): string {
  if (teams.some((team) => team.id === chosen)) {
    return chosen;
  }
  return single && teams.length === 1 ? teams[0].id : "";
}

// Packet 076 round 4: the data of the last ok answer. A failed reload is no answer about a value,
// so it removes no choice.
function useLastOk<T>(result: ApiResult<T> | null): T | null {
  const [last, setLast] = useState<T | null>(null);
  if (result?.kind === "ok" && result.data !== last) {
    setLast(result.data);
  }
  return result?.kind === "ok" ? result.data : last;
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
  // Packet 076: null data for an operational task, which has no project.
  project: ApiResult<ProjectSummary | null> | null;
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
  project: ApiResult<ProjectSummary | null> | null,
): Assignees {
  const next = { ...state, people, project };
  const newPeople = people !== state.people;
  if ((project !== state.project && accessLost(project)) || (newPeople && accessLost(people))) {
    return { ...next, confirmed: null, chosen: [], blocked: "lost" };
  }
  if (project !== state.project && project?.kind === "ok" && next.blocked === "lost") {
    next.blocked = "project-ok";
  }
  if (newPeople && people === null) {
    // Packet 076: the people of another project or team load. The old list confirms nobody.
    return { ...next, confirmed: null };
  }
  if (newPeople && people?.kind === "ok" && next.blocked !== "lost") {
    return { ...next, confirmed: people.data, chosen: confirmedBy(next.chosen, people.data), blocked: null };
  }
  return next;
}

// Review round 3: the fields that the notes show. A queued create goes out only when they did
// not change since the user pressed Create. Packet 076: an operational task shows the team only.
function notesKey(project: ProjectSummary | null, team: Team | undefined, operational = false): string | null {
  if (operational) {
    return JSON.stringify([OPERATIONAL, team?.name ?? null]);
  }
  if (project === null) {
    return null;
  }
  const { name, owner, visibility } = project;
  return JSON.stringify([name, owner.id, owner.name, visibility, team?.name ?? null]);
}

const NOTES_CHANGED = { kind: "notes-changed" } as const;
const NOTES_CHANGED_MESSAGE = "The notes changed. Read them and create again.";

function messageOf(result: ApiResult<unknown>, operational: boolean): string {
  switch (result.kind) {
    case "invalid-reference":
      return "The team, the project or a chosen person is not available. The lists are reloaded.";
    case "forbidden":
      return operational
        ? "You cannot create operational work for this team."
        : "You cannot create a task in this project.";
    default:
      return "The request failed. Try again.";
  }
}

// Packet 100: the record of "More fields" for a scope key (a project ID, `operational` or `none`).
function recordOf(key: string): CreateRecord {
  if (key === "none") {
    return null;
  }
  return key === OPERATIONAL ? { operational: true } : { projectId: key };
}

const direct = <T,>(work: () => Promise<T>): Promise<T | null> => work();

// Packet 076: the loaders of a form without that list. They send no request, so a project board
// form sends the same requests as before.
const NO_ITEMS = (): Promise<ApiResult<never[]>> => Promise.resolve({ kind: "ok", data: [] });
const NO_PROJECT = (): Promise<ApiResult<ProjectSummary | null>> => Promise.resolve({ kind: "ok", data: null });

// Packet 076: the project of the create and the source of the assignee choices. `project` is a
// project ID, `operational` a team ID, and `none` waits for the Project or Operational choice.
type Scope = { kind: "project"; id: string } | { kind: "operational"; id: string } | { kind: "none" };

function scopeOf(fixed: string | undefined, origin: string, teamId: string): Scope {
  if (fixed !== undefined) {
    return { kind: "project", id: fixed };
  }
  if (origin === OPERATIONAL) {
    return teamId === "" ? { kind: "none" } : { kind: "operational", id: teamId };
  }
  return origin === "" ? { kind: "none" } : { kind: "project", id: origin };
}

// Packet 076: an answer that a scope change made old counts as not loaded, until the answer of the
// new scope arrives. The loader of the new scope always gives a new answer object.
function useScopedResult<T>(key: string, result: ApiResult<T> | null): ApiResult<T> | null {
  const [seen, setSeen] = useState<{ key: string; old: ApiResult<T> | null | undefined }>({ key, old: undefined });
  if (seen.key !== key) {
    setSeen({ key, old: result });
  }
  const old = seen.key === key ? seen.old : result;
  return result === old ? null : result;
}

export function TaskForm(props: TaskFormProps) {
  const { projectId: fixedProject, teamId: boardTeam, csrfToken, run, onCreated, onCancel, onSignedOut } = props;
  const refresh = props.refresh ?? 0;
  const onTeamBoard = boardTeam !== undefined;
  // Packet 017 review round 5: the create can wait in the board queue, and a focus check can rotate
  // the token meanwhile. The create reads the token when it starts.
  const token = useRef(csrfToken);
  useLayoutEffect(() => {
    token.current = csrfToken;
  });
  const teamsData = useApiData(listUsableTeams, onSignedOut);
  const [picked, setPicked] = useState<Assignees>(NO_ASSIGNEES);
  // Packet 076: the Project or Operational choice of a team board, and its lists.
  const projectsData = useApiData(onTeamBoard ? listCreatableProjects : NO_ITEMS, onSignedOut);
  const boardsData = useApiData(onTeamBoard ? listTeamBoards : NO_ITEMS, onSignedOut);
  const [chosenOrigin, setChosenOrigin] = useState("");
  const [chosenTeam, setChosenTeam] = useState(boardTeam ?? "");
  // Round 2 (AC-29): the projects and the operational teams whose read denied access in this form.
  // They are no choice until the form closes, also when a stale list still names them.
  const [denied, setDenied] = useState<string[]>([]);
  const [boardLost, setBoardLost] = useState(false);
  // Round 5: a failed reload of the team list removes no team, as for the other lists.
  const teams = useLastOk(teamsData.result) ?? [];
  // Round 2: a team that the list dropped is no choice any more, also when it comes back later.
  // Round 3: only a team that an earlier list answer offered can be dropped. A first answer
  // alone removes nothing, so the board team of a retired team board stays as it was.
  // The last ok answer counts, so a failed answer in between hides no drop.
  const [lastTeams, setLastTeams] = useState<Team[] | null>(null);
  if (teamsData.result?.kind === "ok" && teamsData.result.data !== lastTeams) {
    setLastTeams(teamsData.result.data);
    const offered = lastTeams?.some((item) => item.id === chosenTeam) ?? false;
    if (offered && !teams.some((item) => item.id === chosenTeam)) {
      setChosenTeam("");
      // Round 4 (KX-06, AC-17): the team, the scope and the people that depend on it go, and the
      // user chooses again. The project board keeps its project and its assignees (TK-03.P).
      if (onTeamBoard) {
        setChosenOrigin("");
        setPicked((state) => ({ ...state, chosen: [] }));
      }
    }
  }
  // Round 5 (KX-06): a team board preselects its own team only, never a single other team, also
  // when its team is not usable. The project board keeps its single-team preselection (packet 013).
  const teamId = selectedTeam(teams, chosenTeam, !onTeamBoard);
  const listed = useLastOk(projectsData.result) ?? [];
  const creatable = listed.filter((item) => !denied.includes(item.id));
  const boards = useLastOk(boardsData.result) ?? [];
  const operationalAllowed =
    teamId !== "" && !denied.includes(`${OPERATIONAL}:${teamId}`) && boards.some((board) => board.id === teamId);
  const origin = validOrigin(chosenOrigin, creatable, operationalAllowed);
  if (chosenOrigin !== "" && origin === "" && projectsData.result !== null && boardsData.result !== null) {
    // Round 2: a choice that stopped being valid goes, so a later team or list change never brings
    // it back without the user. The user must choose again.
    setChosenOrigin("");
  }
  const scope = scopeOf(fixedProject, origin, teamId);
  // Packet 100 (DEC-52.11): the fields of "More fields" follow the project choice.
  const recordKey = scope.kind === "project" ? scope.id : scope.kind;
  const record = useMemo<CreateRecord>(() => recordOf(recordKey), [recordKey]);
  const [drafts, setDrafts] = useState<Drafts>({});
  const [moreOpen, setMoreOpen] = useState(false);
  // The number of opens of "More fields". 0: no field read yet. Each open reads the fields again.
  const [moreOpens, setMoreOpens] = useState(0);
  const loadedFields = useCreateFields(record, moreOpens, onSignedOut);
  const moreFields = loadedFields.fields ?? [];
  // Round 2: Create waits for the fields of the opened section, so no filled value drops unseen.
  const fieldsHeld = holdsCreate(loadedFields, moreOpens, drafts);
  const [fieldMessages, setFieldMessages] = useState<Record<string, string>>({});
  const customValues = createValues(moreFields, drafts);
  const scopeKey = JSON.stringify(scope);
  const loadPeople = useCallback(
    (i: Interaction): Promise<ApiResult<Person[]>> => {
      const current = JSON.parse(scopeKey) as Scope;
      if (current.kind === "none") {
        return NO_ITEMS();
      }
      return current.kind === "project" ? listEligiblePeople(current.id, i) : listTeamPeople(current.id, i);
    },
    [scopeKey],
  );
  const peopleData = useApiData(loadPeople, onSignedOut);
  const projectId = scope.kind === "project" ? scope.id : null;
  const loadProject = useCallback(
    (i: Interaction) => (projectId === null ? NO_PROJECT() : getProject(projectId, i)),
    [projectId],
  );
  const projectData = useApiData<ProjectSummary | null>(loadProject, onSignedOut);
  const peopleResult = useScopedResult(scopeKey, peopleData.result);
  const projectResult = useScopedResult(String(projectId), projectData.result);
  // Round 2 (AC-29): a denied read of the chosen project or operational team removes that choice
  // at once, with its name, and the lists load again.
  const lost = onTeamBoard && scope.kind !== "none" && (accessLost(projectResult) || accessLost(peopleResult));
  const lostKey = scope.kind === "project" ? scope.id : scope.kind === "operational" ? `${OPERATIONAL}:${scope.id}` : "";
  if (lost && !denied.includes(lostKey)) {
    setDenied([...denied, lostKey]);
    setChosenOrigin("");
    if (scope.kind === "operational" && scope.id === boardTeam && accessLost(peopleResult)) {
      setBoardLost(true); // round 6: the denied lookup is the board's own team
    }
  }
  const onBoardDenied = props.onBoardDenied;
  useEffect(() => {
    if (boardLost) {
      onBoardDenied?.();
    }
  }, [boardLost, onBoardDenied]);
  const reloadProjects = projectsData.reload;
  const reloadBoards = boardsData.reload;
  useEffect(() => {
    if (denied.length > 0) {
      void reloadProjects("background");
      void reloadBoards("background");
    }
  }, [denied.length, reloadProjects, reloadBoards]);

  if (picked.people !== peopleResult || picked.project !== projectResult) {
    // React: adjust state when an input changes
    setPicked(afterAnswers(picked, peopleResult, projectResult));
  }
  // Round 4 (AC-06, AC-29): a team board Refresh reads the lists and the chosen project again. A
  // project that the new list does not offer leaves the choice (the rule above), with its notes.
  const reloads = useRef({ teamsData, projectsData, boardsData, projectData, peopleData });
  reloads.current = { teamsData, projectsData, boardsData, projectData, peopleData };
  const seenRefresh = useRef(refresh);
  useEffect(() => {
    if (refresh === seenRefresh.current) {
      return;
    }
    seenRefresh.current = refresh;
    for (const data of Object.values(reloads.current)) {
      void data.reload("background");
    }
  }, [refresh]);
  // Review round 3: after an access loss, a successful project read asks for the people again.
  const reloadPeople = peopleData.reload;
  useEffect(() => {
    if (picked.blocked === "project-ok") {
      void reloadPeople("background");
    }
  }, [picked.blocked, reloadPeople]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);

  const blocked = picked.blocked !== null;
  const people = !blocked && peopleResult?.kind === "ok" ? peopleResult.data : null;
  const assignees = blocked || picked.confirmed === null ? [] : confirmedBy(picked.chosen, picked.confirmed);
  const project = projectResult?.kind === "ok" ? projectResult.data : null;
  const team = teams.find((item) => item.id === teamId);
  const operational = scope.kind === "operational";
  const notes = notesKey(project, team, operational);
  // Review round 3 (AC-29 queued update): a create that waits in the board queue reads the values
  // that are current when it starts, as it reads the token. Packet 076: also the project.
  const current = useRef({ teamId, assignees, notes, projectId, operational, customValues });
  useLayoutEffect(() => {
    current.current = { teamId, assignees, notes, projectId, operational, customValues };
  });

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pendingRef.current || fieldsHeld) {
      return;
    }
    if (onTeamBoard && teamId === "") {
      // Round 4: a team board form sends nothing without a responsible team that the user sees.
      setErrors({ team_id: [TEAM_REQUIRED], ...(scope.kind === "none" && { project_id: [ORIGIN_REQUIRED] }) });
      return;
    }
    if (scope.kind === "none" && onTeamBoard) {
      // KX-06: the Project or Operational choice is required. Without it the server would save an
      // operational task, so nothing goes out.
      setErrors({ project_id: [ORIGIN_REQUIRED] });
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    setFieldMessages({});
    // The notes and the scope that the user saw when pressing Create. Round 2: two projects can
    // give the same notes, so the project, the team and the origin are compared too.
    const shown = JSON.stringify([notes, projectId, teamId, operational]);
    // Packet 051 round 3: the session of the write, set when the write starts.
    let session: SessionHandle | null = null;
    const work = (): Promise<ApiResult<unknown> | typeof NOTES_CHANGED> => {
      session = currentSession();
      const now = current.current;
      // The notes or the scope changed, or the project read lost access, while the create waited:
      // send nothing.
      if (now.notes === null || JSON.stringify([now.notes, now.projectId, now.teamId, now.operational]) !== shown) {
        return Promise.resolve(NOTES_CHANGED);
      }
      const body: TaskCreateBody = {
        title,
        ...(now.projectId !== null && { project_id: now.projectId }),
        ...(description !== "" && { description }),
        ...(now.teamId !== "" && { team_id: now.teamId }),
        ...(now.assignees.length > 0 && { assignee_ids: now.assignees.map((person) => person.id) }),
        ...(now.customValues !== undefined && { custom_values: now.customValues }),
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
      onSignedOut(result.reason);
    } else if (result.kind === "invalid") {
      setErrors(fieldErrors(result.items, onTeamBoard ? TEAM_FIELDS : FIELDS));
    } else if (result.kind === "field-refused" && result.key !== undefined) {
      // Packet 100: the refusal of packet 086 names the key. It shows next to that field.
      const field = moreFields.find((item) => item.key === result.key);
      setFieldMessages({ [result.key]: createRefusal(result.problem, field) });
      setMoreOpen(true);
    } else {
      setErrors({ [FORM_LEVEL]: [messageOf(result, operational)] });
      if (result.kind === "invalid-reference" && isCurrentSession(session)) {
        void teamsData.reload("background");
        void peopleData.reload("background");
        void projectData.reload("background");
        if (onTeamBoard) {
          void projectsData.reload("background");
          void boardsData.reload("background");
        }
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
          onChange={(e) => {
            setChosenTeam(e.target.value);
          }}
          {...describedBy("task-team-error", errors.team_id)}
        >
          {/* Round 4: a blank team shows as blank, also with one team left after a drop. */}
          {(teams.length !== 1 || teamId === "") && <option value="">Choose a team</option>}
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
      {onTeamBoard && (
        <OriginField
          value={origin}
          projects={creatable}
          operationalAllowed={operationalAllowed}
          failed={[projectsData.result, boardsData.result].some((item) => item !== null && item.kind !== "ok")}
          errors={errors.project_id}
          onChange={setChosenOrigin}
        />
      )}
      {scope.kind !== "none" && (
        <TaskAssigneePicker
          people={people}
          failed={!blocked && peopleResult !== null && peopleResult.kind !== "ok"}
          chosen={assignees}
          disabled={pending}
          errors={errors.assignee_ids}
          onChange={(chosen) => setPicked((state) => ({ ...state, chosen }))}
        />
      )}
      <MoreFields
        loaded={loadedFields}
        record={record}
        drafts={drafts}
        onChange={(key: string, draft: Draft) => setDrafts((current) => ({ ...current, [key]: draft }))}
        errors={fieldMessages}
        open={moreOpen}
        onOpenChange={(open: boolean) => {
          setMoreOpen(open);
          if (open) {
            setMoreOpens((count) => count + 1);
          }
        }}
        disabled={pending}
      />
      {project !== null && <TaskCreateNotes project={project} team={team ?? null} />}
      {operational && <OperationalNotes team={team ?? null} />}
      {projectResult !== null && projectResult.kind !== "ok" && (
        <div className="actions">
          <p role="alert">The owner and visibility notes failed to load. Create waits for them.</p>
          <Button variant="outline" type="button" onClick={() => void projectData.reload("user")}>
            Try again
          </Button>
        </div>
      )}
      <div className="actions">
        {/* KX-06: the notes show before the user saves, so Create waits for them. */}
        {fieldsHeld && loadedFields.failed && (
          // Round 3: a failed read holds Create while a filled value cannot show. Try again reads
          // the fields once more, and Discard clears the field values, so Create always returns.
          <div className="actions">
            <p>{FIELDS_FAILED}</p>
            <Button variant="outline" type="button" onClick={() => setMoreOpens((count) => count + 1)}>
              Try again
            </Button>
            <Button variant="outline" type="button" onClick={() => setDrafts({})}>
              Discard field values
            </Button>
          </div>
        )}
        {fieldsHeld && !loadedFields.failed && !moreOpen && <p>{FIELDS_LOADING}</p>}
        {/* Packet 105 (spec 063 item 1): inactive, not disabled, during the create, so the focused
            button keeps the focus. The submit ignores a second press (pendingRef). */}
        <Button
          type="submit"
          disabled={fieldsHeld || (scope.kind === "project" && project === null)}
          aria-disabled={pending || undefined}
        >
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

// Packet 076: the chosen Project or Operational value while the lists still offer it, or "".
function validOrigin(chosen: string, projects: { id: string }[], operationalAllowed: boolean): string {
  if (chosen === OPERATIONAL) {
    return operationalAllowed ? chosen : "";
  }
  return projects.some((project) => project.id === chosen) ? chosen : "";
}

interface OriginFieldProps {
  value: string;
  projects: { id: string; display_id: string; name: string }[];
  operationalAllowed: boolean;
  failed: boolean;
  errors: string[] | undefined;
  onChange: (value: string) => void;
}

// Packet 076 (KX-06): the required Project or Operational choice of a team board.
function OriginField({ value, projects, operationalAllowed, failed, errors, onChange }: OriginFieldProps) {
  return (
    <div className="field">
      <label htmlFor="task-origin">Project or Operational</label>
      <NativeSelect
        id="task-origin"
        value={value}
        required
        onChange={(e) => onChange(e.target.value)}
        {...describedBy("task-origin-error", errors)}
      >
        <option value="">Choose a project or Operational</option>
        {operationalAllowed && <option value={OPERATIONAL}>Operational (no project)</option>}
        {projects.map((project) => (
          <option key={project.id} value={project.id}>
            {project.name} ({project.display_id})
          </option>
        ))}
      </NativeSelect>
      <FieldError id="task-origin-error" messages={errors} />
      {failed && <p role="alert">The project choices could not be loaded.</p>}
    </div>
  );
}
