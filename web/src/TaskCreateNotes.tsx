// Packet 045: "Show owner/team/visibility implications before the user saves" (KX-06). The texts
// come from AC-03 and AC-04 (who reads a project task), AC-15 (who moves it out of the project),
// AC-17 and AC-18 (team membership opens no restricted project) and AC-02 (viewers). They name no
// grantee: the grant list is for the owner and administrators only (AC-12).
import type { ProjectSummary } from "./projectsApi";
import { personName } from "./taskApi";

interface TaskCreateNotesProps {
  project: ProjectSummary;
  // The chosen responsible team, or null before the user chooses one.
  team: { name: string } | null;
}

export function TaskCreateNotes({ project, team }: TaskCreateNotesProps) {
  const restricted = project.visibility === "restricted";
  return (
    <section aria-labelledby="task-notes-heading">
      <h4 id="task-notes-heading">Before you save</h4>
      <ul>
        <li>
          Project: {project.name}. Project owner: {personName(project.owner)}. The project owner and service
          administrators can move the task to another project or out of the project.
        </li>
        <li>
          {team === null ? "Responsible team: choose a team." : `Responsible team: ${team.name}.`}
          {team !== null &&
            restricted &&
            ` Members of ${team.name} can read the task only if they have access to ${project.name}.`}
        </li>
        <li>
          {restricted
            ? `Visibility: restricted. Only the project owner, the people and teams with access to ${project.name}, and service administrators can read the task.`
            : "Visibility: organisation. All Contributors and service administrators can read the task."}
        </li>
        <li>Portfolio viewers see only the task counts of the project.</li>
      </ul>
    </section>
  );
}
