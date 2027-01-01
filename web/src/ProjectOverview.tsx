// Packet 152 (spec 147 section a, DEC-62.1, DEC-62.18): the project page at
// /projects/{id}/overview. It shows the project information (PR-02), the manual status (PR-03), the
// read-only owner and the task counts under Unarchived only (D-06, DEC-62.7). Every reader of the
// project reads it, a Portfolio viewer too (AC-02, AT-38). The owner and administrators edit it
// (AC-10). The sections of later packets (RAG, updates, risks and issues, access, custom fields
// and history) are not on the page yet.
//
// Packet 154 (spec 147 section g): the RAG section for every reader, with the change Dialog for the
// owner and administrators, and the project history section for them only. A `detail` change, a
// RAG change included, reloads the page. The history reads again only when the revision changes (a
// save or a `detail` change) or on Refresh. A `counts` reload keeps its loaded pages.
//
// Packet 153 (spec 147 section h, AT-62): the page subscribes to `project:{project_id}`. A `detail`
// or `counts` change reloads it after the 300 ms window. An access closure or a refetch purges the
// shown project in every tab, then the page reads again (AC-29).
//
// Packet 160 (spec 147 sections a and c, I4-06): the written updates section for every reader. An
// `updates` or `withdrawn` change reads the update lists again, not the project. A `withdrawn`
// change whose read fails hides the list (AC-29).
//
// Packet 165 (spec 147 section d, I4-11): the access section for the owner and administrators
// only, with the manager view. A save reads the project again. A `detail` change (an owner or
// visibility change) and a `view.refetch` read it again too, and an access loss purges the page,
// which closes the section.
//
// Packet 162 (spec 147 section b, I4-08): the risks and issues register for every reader, with the
// unresolved counts. A `risks_issues` change reads the register and the project (the counts). A
// `withdrawn` change names no record, so it reads the update lists, the register and the project.
//
// Packet 166 (spec 147 section e, I4-12b): the archive and restore control for the owner and
// administrators. An `archive` change reads the project again.
import { useCallback, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type Me, type OnSignedOut, type SessionHandle, canWrite, isCurrentSession } from "./api";
import {
  LIFECYCLE_LABELS,
  PRIORITY_LABELS,
  VISIBILITY_LABELS,
  WORKFLOW_LABELS,
  WORKFLOW_STATES,
} from "./labels";
import { Link } from "./Link";
import { useLiveClient } from "./liveContext";
import { ProjectEditForm } from "./ProjectEditForm";
import { ProjectAccess } from "./ProjectAccess";
import { ProjectHistory } from "./ProjectHistory";
import { RagSection } from "./ProjectRag";
import { ProjectArchive } from "./ProjectArchive";
import { type ProjectDetail, getProjectDetail } from "./projectsApi";
import { ProjectUpdates } from "./ProjectUpdates";
import { RiskIssueRegister } from "./RiskIssueRegister";
import { type Navigate, PROJECTS_PATH, projectPath } from "./route";
import { TableScroll } from "./TableScroll";
import { useApiData } from "./useApiData";
import { useLiveProject } from "./useLiveProject";
import type { ListSignal } from "./usePagedList";
import type { UpdateSignal } from "./useUpdateList";

// Packet 153: the change types that the page shows. Later packets add their own.
// Packet 166: `archive`, a project archive or restore.
const PAGE_CHANGES: ReadonlySet<string> = new Set(["detail", "counts", "updates", "withdrawn", "risks_issues", "archive"]);
// Packet 160: the change types that read the project again. The others read the update lists.
// Packet 162: a risk/issue change reads the project too, for the unresolved counts.
const PROJECT_CHANGES: readonly string[] = ["detail", "counts", "risks_issues", "withdrawn", "archive"];
const UPDATE_CHANGES: readonly string[] = ["updates", "withdrawn"];
const RISK_CHANGES: readonly string[] = ["risks_issues", "withdrawn"];

// Packet 153 (AC-29): an answer with the purge generation of its request. After a purge, the page
// shows no answer to a request that it sent before, also one that arrived but did not render yet.
interface Tagged {
  detail: ProjectDetail;
  generation: number;
}

function tagged(result: ApiResult<ProjectDetail>, generation: number): ApiResult<Tagged> {
  return result.kind === "ok" ? { kind: "ok", data: { detail: result.data, generation } } : result;
}

interface ProjectOverviewProps {
  projectId: string;
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

// The project of the newest ok answer, or of the newest saved edit. A failed reload keeps it, so an
// open form keeps its draft. A not-found or denied answer drops it: the project is gone, or the
// reader lost access. Round 2: `apply` shows the answer of a save at once, before the reread.
// Packet 153: an ok answer of an older purge generation shows nothing.
function useShownProject(result: ApiResult<Tagged> | null, generation: number) {
  const [shown, setShown] = useState<ProjectDetail | null>(null);
  const [seen, setSeen] = useState(result);
  if (seen !== result) {
    setSeen(result);
    if (result?.kind === "ok") {
      if (result.data.generation === generation) {
        setShown(result.data.detail);
      }
    } else if (result !== null && result.kind !== "failed") {
      setShown(null);
    }
  }
  // A state update during render runs this hook again before the commit, so `shown` is current.
  return { project: shown, apply: setShown, drop: () => setShown(null) };
}

export function ProjectOverview({ projectId, me, navigate, onSignedOut }: ProjectOverviewProps) {
  // Packet 153: the purge generation. The ref gives it to each request, the state to the render.
  const generationRef = useRef(0);
  const [generation, setGeneration] = useState(0);
  const load = useCallback(
    (interaction: "user" | "background") => {
      const sent = generationRef.current;
      return getProjectDetail(projectId, interaction).then((answer) => tagged(answer, sent));
    },
    [projectId],
  );
  const { result, reload } = useApiData(load, onSignedOut);
  const { project, apply, drop } = useShownProject(result, generation);
  const [editing, setEditing] = useState(false);
  const [notice, setNotice] = useState("");
  // Packet 154 round 2: each Refresh press. The history reads again on a press or a new revision.
  const [refreshes, setRefreshes] = useState(0);
  // AC-10, LIF-02: the manager view holds `revision`. An archived project is read-only.
  const editable = project !== null && project.revision !== undefined && !project.archived;
  // Round 2: a reread that hides the form also closes it, so it cannot reopen with no click.
  if (editing && !editable) {
    setEditing(false);
  }
  const editButton = useEditFocus(editing && editable);
  const background = () => void reload("background");
  const updates = useUpdateRouting(background);
  useLiveProject(
    useLiveClient(),
    projectId,
    {
      changes: PAGE_CHANGES,
      reload: updates.reload,
      // AC-29: no shown data and no open form stay after an access loss. Then the page reads again.
      purge: () => {
        generationRef.current += 1;
        setGeneration(generationRef.current);
        drop();
        setEditing(false);
        background();
      },
      // RT-07: a confirmed subscription reads the project and the update lists.
      subscribed: updates.subscribed,
    },
    project,
  );

  // Round 2: the answer of the save is the manager view, so the page shows it at once. A failed or
  // skipped reread then still shows the saved values.
  const onSaved = (saved: ProjectDetail | null, session: SessionHandle | null) => {
    if (saved !== null) {
      apply(saved);
    }
    setEditing(false);
    setNotice("Saved.");
    // A reload after a write is a refetch, only in the session of the write (packet 051 round 3).
    if (isCurrentSession(session)) {
      void reload("background");
    }
  };

  // Packet 166: the answer of an archive or restore is the manager view, shown at once.
  const onArchiveSaved = (saved: ProjectDetail | null, session: SessionHandle | null, message: string) => {
    if (saved !== null) {
      apply(saved);
    }
    setNotice(message);
    if (isCurrentSession(session)) {
      void reload("background");
    }
  };

  return (
    <section aria-labelledby="project-heading">
      <p className="flex flex-wrap gap-4">
        <Link to={PROJECTS_PATH} navigate={navigate}>
          All projects
        </Link>
        {/* AC-02: a Portfolio viewer gets no board. */}
        {canWrite(me.role) && project !== null && (
          <Link to={projectPath(project.id)} navigate={navigate}>
            Open board
          </Link>
        )}
      </p>
      <h2 id="project-heading" tabIndex={-1}>
        {project === null ? "Project" : `${project.name} (${project.display_id})`}
      </h2>
      <LoadState result={result} shown={project !== null} />
      {project !== null && (
        <>
          {project.archived && <p className="font-semibold">Project archived</p>}
          <ProjectFacts project={project} />
          <RagSection
            project={project}
            csrfToken={me.csrf_token}
            onSaved={onSaved}
            onStale={() => void reload("background")}
            onSignedOut={onSignedOut}
          />
          <TaskCountTable project={project} />
          <ProjectUpdates
            project={project}
            me={me}
            signal={updates.signal}
            refreshes={refreshes}
            onDenied={background}
            onSignedOut={onSignedOut}
          />
          <RiskIssueRegister
            project={project}
            me={me}
            signal={updates.riskSignal}
            refreshes={refreshes}
            onChanged={background}
            onDenied={background}
            onSignedOut={onSignedOut}
          />
          {/* AC-13, AT-38: only the manager view (the owner and administrators) shows the control. */}
          {project.revision !== undefined && (
            <ProjectArchive
              project={project}
              csrfToken={me.csrf_token}
              onSaved={onArchiveSaved}
              onStale={background}
              onSignedOut={onSignedOut}
            />
          )}
          <div className="actions">
            {editable && !editing && (
              <Button
                type="button"
                ref={editButton}
                onClick={() => {
                  setNotice("");
                  setEditing(true);
                }}
              >
                Edit project
              </Button>
            )}
            <Button
              variant="outline"
              type="button"
              onClick={() => {
                setRefreshes((count) => count + 1);
                void reload("user");
              }}
            >
              Refresh
            </Button>
          </div>
        </>
      )}
      <p role="status">{notice}</p>
      {project !== null && editable && editing && (
        <ProjectEditForm
          project={project}
          csrfToken={me.csrf_token}
          onSaved={onSaved}
          onStale={() => void reload("background")}
          onCancel={() => setEditing(false)}
          onSignedOut={onSignedOut}
        />
      )}
      {/* AC-12: only the manager view (the owner and administrators) shows the access section. */}
      {project?.revision !== undefined && (
        <PageAccess project={project} csrfToken={me.csrf_token} apply={apply} reload={reload} onSignedOut={onSignedOut} />
      )}
      {/* AC-10 note 6: only the manager view (the owner and administrators) shows the history. */}
      {project !== null && project.revision !== undefined && (
        <ProjectHistory
          projectId={project.id}
          revision={project.revision}
          refreshes={refreshes}
          onSignedOut={onSignedOut}
        />
      )}
    </section>
  );
}

// Packet 165: the access section. A save shows the answer of the route at once, when it is a
// manager view, then reads the project again in the session of the write. A refusal that can mean
// the project changed reads it again too.
interface PageAccessProps {
  project: ProjectDetail;
  csrfToken: string;
  apply: (saved: ProjectDetail) => void;
  reload: (interaction: "user" | "background") => unknown;
  onSignedOut: OnSignedOut;
}

function PageAccess({ project, csrfToken, apply, reload, onSignedOut }: PageAccessProps) {
  if (project.revision === undefined) {
    return null;
  }
  return (
    <ProjectAccess
      project={{ ...project, revision: project.revision }}
      csrfToken={csrfToken}
      onChanged={(session, saved) => {
        if (saved !== null) {
          apply(saved);
        }
        if (isCurrentSession(session)) {
          void reload("background");
        }
      }}
      onStale={() => void reload("background")}
      onSignedOut={onSignedOut}
    />
  );
}

// Packet 160: routes the live change types. `detail` and `counts` read the project, `updates` and
// `withdrawn` give the update lists a new signal. A reload after an access loss names no change type.
// Packet 162: `risks_issues` and `withdrawn` give the register a new signal.
function useUpdateRouting(background: () => void) {
  const [signal, setSignal] = useState<UpdateSignal>({ withdrawn: false });
  const [riskSignal, setRiskSignal] = useState<ListSignal>({ withdrawn: false });
  const reload = (changes: ReadonlySet<string>) => {
    const has = (names: readonly string[]) => changes.size === 0 || names.some((name) => changes.has(name));
    if (has(PROJECT_CHANGES)) {
      background();
    }
    if (has(UPDATE_CHANGES)) {
      setSignal({ withdrawn: changes.has("withdrawn") });
    }
    if (has(RISK_CHANGES)) {
      setRiskSignal({ withdrawn: changes.has("withdrawn") });
    }
  };
  const subscribed = () => {
    background();
    setSignal({ withdrawn: false });
    setRiskSignal({ withdrawn: false });
  };
  return { signal, riskSignal, reload, subscribed };
}

// KX-09: a failed load and a project that the reader cannot read give different messages. A
// project that the reader cannot read gets the same message as a missing one (AC-03, the board).
function LoadState({ result, shown }: { result: ApiResult<Tagged> | null; shown: boolean }) {
  if (result === null) {
    return <p>Loading.</p>;
  }
  if (result.kind === "not-found" || result.kind === "forbidden") {
    return <p role="alert">This project was not found.</p>;
  }
  if (result.kind === "failed" || result.kind === "conflict" || result.kind === "invalid") {
    return (
      <p role="alert">
        {shown ? "The project did not reload. Try Refresh." : "The project could not be loaded. Try Refresh."}
      </p>
    );
  }
  return null;
}

function dateText(value: string | null): string {
  return value ?? "Not set";
}

// PR-02: the project information. The owner is read-only here: an owner transfer has its own action
// (01 section 6.5, I4-10). The description is plain text.
function ProjectFacts({ project }: { project: ProjectDetail }) {
  return (
    <div className="panel">
      <dl className="task-facts" aria-label="Project information">
        <dt>Status</dt>
        <dd>{LIFECYCLE_LABELS[project.lifecycle_status] ?? project.lifecycle_status}</dd>
        <dt>Priority</dt>
        <dd>{PRIORITY_LABELS[project.priority] ?? project.priority}</dd>
        <dt>Start date</dt>
        <dd>{dateText(project.start_date)}</dd>
        <dt>Target date</dt>
        <dd>{dateText(project.target_date)}</dd>
        <dt>Owner</dt>
        <dd>{project.owner.name}</dd>
        <dt>Visibility</dt>
        <dd>{VISIBILITY_LABELS[project.visibility] ?? project.visibility}</dd>
      </dl>
      <h3>Description</h3>
      <p className="whitespace-pre-wrap break-words">{project.description ?? "No description."}</p>
    </div>
  );
}

// PR-03, D-03.C: the four counts, aggregates only. D-06, DEC-62.7: Unarchived only, the default
// scope. The scope choice comes later (I4-13).
function TaskCountTable({ project }: { project: ProjectDetail }) {
  return (
    <>
      <h3 id="project-counts-heading">Task counts</h3>
      <p className="text-sm text-muted-foreground">Unarchived only</p>
      <TableScroll label="Task counts table">
        <table aria-labelledby="project-counts-heading">
          <thead>
            <tr>
              {WORKFLOW_STATES.map((state) => (
                <th scope="col" key={state}>
                  {WORKFLOW_LABELS[state]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              {WORKFLOW_STATES.map((state) => (
                <td key={state} className="tabular-nums">
                  {project.task_counts[state]}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </TableScroll>
    </>
  );
}

// As the task page does (packet 105, KX-09): the open form gives the focus to its Name field. When
// the form closes after Save or Cancel, Edit project gets it back. Focus that the user moved stays.
function useEditFocus(editing: boolean) {
  const editButton = useRef<HTMLButtonElement>(null);
  const wasEditing = useRef(false);
  useEffect(() => {
    const active = document.activeElement;
    if (editing) {
      document.getElementById("project-edit-name")?.focus();
    } else if (wasEditing.current && (active === null || active === document.body)) {
      editButton.current?.focus();
    }
    wasEditing.current = editing;
  }, [editing]);
  return editButton;
}
