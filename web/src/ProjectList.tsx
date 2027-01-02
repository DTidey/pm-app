// Packet 013: the combined project list (PR-01, PR-03) with Create project (AC-05).
// Packet 167 (D-06, DEC-62.7): a scope choice. The rows and the counts follow the chosen scope,
// Unarchived only by default. An archived project row shows the label "Project archived".
// Packet 172 (spec 147 section f, AT-76, AC-29 rule 9): each row shows the set values of the fields
// that the server returns. A project purge of any tab (`projectPurge.ts`) hides the values of that
// project at once, and the list reads again. An answer to a request sent before the purge does not
// show (useApiData: the newest load wins).
import { useCallback, useEffect, useId, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import { type OnSignedOut, type ApiResult, type Me, type SessionHandle, canWrite, isCurrentSession } from "./api";
import { ARCHIVE_SCOPES, ARCHIVE_SCOPE_LABELS, type ArchiveScope, isArchiveScope, listProjectsInScope } from "./archiveViewsApi";
import { ArchiveLabels } from "./ArchiveLabels";
import { displayValue } from "./customFields";
import { LIFECYCLE_LABELS, WORKFLOW_LABELS, WORKFLOW_STATES } from "./labels";
import { Link } from "./Link";
import { ProjectForm } from "./ProjectForm";
import { useProjectPurges } from "./projectPurge";
import type { Project, ProjectPage } from "./projectsApi";
import { type Navigate, projectOverviewPath, projectPath } from "./route";
import { useApiData } from "./useApiData";
import { TableScroll } from "./TableScroll";

interface ProjectListProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

export function ProjectList({ me, navigate, onSignedOut }: ProjectListProps) {
  const [scope, setScope] = useState<ArchiveScope>("unarchived_only");
  const load = useCallback((interaction: "user" | "background") => listProjectsInScope(scope, interaction), [scope]);
  const { result, reload } = useApiData(load, onSignedOut);
  const hidden = usePurgedValues(result, reload);
  const [formOpen, setFormOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const writer = canWrite(me.role);
  const createButton = useFormFocus(formOpen);

  const onCreated = (project: Project, session: SessionHandle | null) => {
    setFormOpen(false);
    setNotice(`Project ${project.display_id} created: ${project.name}`);
    // A reload after a write is a refetch, not a user action (SES-01 item 3). Packet 051 round 3:
    // only in the session of the write.
    if (isCurrentSession(session)) {
      void reload("background");
    }
  };

  return (
    <section aria-labelledby="projects-heading">
      <h2 id="projects-heading">Projects</h2>
      <div className="actions">
        {writer && !formOpen && (
          <Button
            type="button"
            ref={createButton}
            onClick={() => {
              setNotice("");
              setFormOpen(true);
            }}
          >
            Create project
          </Button>
        )}
        <Button variant="outline" type="button" onClick={() => void reload("user")}>
          Refresh
        </Button>
      </div>
      <ScopeChoice scope={scope} onChange={setScope} />
      <p role="status">{notice}</p>
      {writer && formOpen && (
        <ProjectForm
          csrfToken={me.csrf_token}
          onCreated={onCreated}
          onCancel={() => setFormOpen(false)}
          onSignedOut={onSignedOut}
        />
      )}
      <ProjectTable result={result} hidden={hidden} writer={writer} navigate={navigate} />
    </section>
  );
}

// AC-29 rule 9: the projects whose values a purge removed from the shown answer. The next answer
// is newer than the purge, so it shows again in full.
function usePurgedValues(
  result: ApiResult<ProjectPage> | null,
  reload: (interaction: "background") => Promise<void>,
): ReadonlySet<string> {
  const purges = useProjectPurges();
  const shown = useRef(result);
  shown.current = result;
  const [purged, setPurged] = useState<{ result: ApiResult<ProjectPage> | null; ids: ReadonlySet<string> }>({
    result: null,
    ids: new Set(),
  });
  useEffect(
    () =>
      purges.subscribe((projectId) => {
        const current = shown.current;
        if (current?.kind !== "ok" || !current.data.items.some((project) => project.id === projectId)) {
          return; // not a project of this list
        }
        setPurged((before) => ({
          result: current,
          ids: new Set([...(before.result === current ? before.ids : []), projectId]),
        }));
        void reload("background");
      }),
    [purges, reload],
  );
  return purged.result === result ? purged.ids : NO_IDS;
}

const NO_IDS: ReadonlySet<string> = new Set();

// Packet 105 (spec 063 item 3, KX-09): as the task create form does, the open form gives the focus
// to its Name field. When the form closes after Create or Cancel, Create project gets it back. Focus
// that the user moved to another control stays.
function useFormFocus(formOpen: boolean) {
  const createButton = useRef<HTMLButtonElement>(null);
  const wasOpen = useRef(false);
  useEffect(() => {
    if (formOpen) {
      document.getElementById("project-name")?.focus();
    } else if (wasOpen.current) {
      const active = document.activeElement;
      if (active === null || active === document.body) {
        createButton.current?.focus();
      }
    }
    wasOpen.current = formOpen;
  }, [formOpen]);
  return createButton;
}

interface ProjectTableProps {
  result: ApiResult<ProjectPage> | null;
  // The projects whose values a purge removed (AC-29 rule 9)
  hidden: ReadonlySet<string>;
  writer: boolean;
  navigate: Navigate;
}

// A Portfolio viewer gets no board (AC-02). Packet 152 (spec 147 section a, AT-38): the name links
// a viewer to the project page, and a Contributor or administrator to the board.
function ProjectTable({ result, hidden, writer, navigate }: ProjectTableProps) {
  if (result === null) {
    return <p>Loading.</p>;
  }
  if (result.kind === "signed-out") {
    return null;
  }
  if (result.kind !== "ok") {
    return <p role="alert">The projects could not be loaded. Try Refresh.</p>;
  }
  const { items, total } = result.data;
  if (items.length === 0) {
    return <p>No projects.</p>;
  }
  // Packet 172: the Fields column shows when a row holds a readable field.
  const withFields = items.some((project) => (project.custom_values ?? []).length > 0);
  return (
    <>
      <TableScroll label="Projects table">
        <table>
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Name</th>
              <th scope="col">Status</th>
              {WORKFLOW_STATES.map((state) => (
                <th scope="col" key={state}>
                  {WORKFLOW_LABELS[state]}
                </th>
              ))}
              {withFields && <th scope="col">Fields</th>}
            </tr>
          </thead>
          <tbody>
            {items.map((project) => (
              <tr key={project.id}>
                <td className="text-muted-foreground">{project.display_id}</td>
                <td className="font-semibold">
                  <Link
                    to={writer ? projectPath(project.id) : projectOverviewPath(project.id)}
                    navigate={navigate}
                  >
                    {project.name}
                  </Link>
                  {project.archived === true && <ArchiveLabels labels={["project_archived"]} />}
                </td>
                <td>{LIFECYCLE_LABELS[project.lifecycle_status] ?? project.lifecycle_status}</td>
                {WORKFLOW_STATES.map((state) => (
                  <td key={state} className="tabular-nums">
                    {project.task_counts[state]}
                  </td>
                ))}
                {withFields && (
                  <td>
                    <RowValues project={project} hidden={hidden.has(project.id)} />
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </TableScroll>
      {total > items.length && (
        <p>
          {items.length} of {total} shown.
        </p>
      )}
    </>
  );
}

// AT-76: the set values only. The server sends no "Contributors only" field to a Portfolio viewer
// and no task field (AC-25 rule 10). The project page shows every field.
function RowValues({ project, hidden }: { project: Project; hidden: boolean }) {
  const shown = hidden
    ? []
    : (project.custom_values ?? []).flatMap((field) => {
        const text = displayValue(field, field.value, field.people);
        return text === null ? [] : [{ key: field.key, label: field.label, text }];
      });
  if (shown.length === 0) {
    return null;
  }
  return (
    <dl className="project-row-fields">
      {shown.map(({ key, label, text }) => (
        <div key={key}>
          <dt>{label}</dt>
          <dd>{text}</dd>
        </div>
      ))}
    </dl>
  );
}

function ScopeChoice({ scope, onChange }: { scope: ArchiveScope; onChange: (scope: ArchiveScope) => void }) {
  const id = useId();
  return (
    <div className="flex items-center gap-2">
      <label htmlFor={id} className="text-sm">
        Archive scope
      </label>
      <NativeSelect
        id={id}
        value={scope}
        onChange={(event) => {
          if (isArchiveScope(event.target.value)) {
            onChange(event.target.value);
          }
        }}
      >
        {ARCHIVE_SCOPES.map((value) => (
          <option key={value} value={value}>
            {ARCHIVE_SCOPE_LABELS[value]}
          </option>
        ))}
      </NativeSelect>
    </div>
  );
}
