// Packet 168 (spec 147 section f, AT-54, AT-56): the organisation project fields of the project
// page. The owner and administrators (the manager view) set a value on a project that is not
// archived (AC-10, LIF-02). The save is a project `PATCH` with `custom_values` and `If-Match` on
// the project revision (CON-01). Every other reader sees the values only.
import type { OnSignedOut, SessionHandle } from "./api";
import { type ProjectDetail, isProjectDetail, updateProject } from "./projectsApi";
import { RecordFields } from "./RecordFields";

interface ProjectFieldValuesProps {
  project: ProjectDetail;
  csrfToken: string;
  onSaved: (saved: ProjectDetail | null, session: SessionHandle | null) => void;
  onStale: () => void;
  onSignedOut: OnSignedOut;
}

export function ProjectFieldValues({ project, csrfToken, onSaved, onStale, onSignedOut }: ProjectFieldValuesProps) {
  const revision = project.revision;
  const writer = revision !== undefined && !project.archived;
  return (
    // The key resets an open editor for another project. App.tsx also keys the page by project.
    <RecordFields
      key={project.id}
      idPrefix="project-field"
      level={3}
      fields={project.custom_values ?? []}
      writer={writer}
      record={{ projectRecordId: project.id }}
      write={{
        save: (values) => updateProject(project.id, revision ?? 0, { custom_values: values }, csrfToken),
        onSaved: (saved, session) => onSaved(isProjectDetail(saved, project.id) ? saved : null, session),
        onStale,
        onSignedOut,
      }}
    />
  );
}
