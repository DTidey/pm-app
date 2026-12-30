// Packet 013: the combined project list (PR-01, PR-03) with Create project (AC-05).
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type OnSignedOut, type ApiResult, type Me, type SessionHandle, canWrite, isCurrentSession } from "./api";
import { LIFECYCLE_LABELS, WORKFLOW_LABELS, WORKFLOW_STATES } from "./labels";
import { Link } from "./Link";
import { ProjectForm } from "./ProjectForm";
import { type Project, type ProjectPage, listProjects } from "./projectsApi";
import { type Navigate, projectOverviewPath, projectPath } from "./route";
import { useApiData } from "./useApiData";
import { TableScroll } from "./TableScroll";

interface ProjectListProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

export function ProjectList({ me, navigate, onSignedOut }: ProjectListProps) {
  const { result, reload } = useApiData(listProjects, onSignedOut);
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
      <p role="status">{notice}</p>
      {writer && formOpen && (
        <ProjectForm
          csrfToken={me.csrf_token}
          onCreated={onCreated}
          onCancel={() => setFormOpen(false)}
          onSignedOut={onSignedOut}
        />
      )}
      <ProjectTable result={result} writer={writer} navigate={navigate} />
    </section>
  );
}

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
  writer: boolean;
  navigate: Navigate;
}

// A Portfolio viewer gets no board (AC-02). Packet 152 (spec 147 section a, AT-38): the name links
// a viewer to the project page, and a Contributor or administrator to the board.
function ProjectTable({ result, writer, navigate }: ProjectTableProps) {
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
                </td>
                <td>{LIFECYCLE_LABELS[project.lifecycle_status] ?? project.lifecycle_status}</td>
                {WORKFLOW_STATES.map((state) => (
                  <td key={state} className="tabular-nums">
                    {project.task_counts[state]}
                  </td>
                ))}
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
