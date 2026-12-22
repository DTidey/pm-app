// Packet 045: "Show owner/team/visibility implications before the user saves" (KX-06). The texts
// come from these rules:
// - AC-03 and AC-04: who reads a project task, suspension first, retired teams give nothing
// - AC-15, AC-17 and LIF-03: who moves the task to another project or to operational work, and when
// - AC-04: an owner acts only as an enabled Contributor or administrator
// - DEC-32.1: membership of a retired team gives nothing, also for AC-17
// - AC-18: team membership opens no restricted project
// - AC-02: viewers read the counts of readable projects only.
// The notes name no grantee: the grant list is for the owner and administrators (AC-12).
import type { ProjectSummary } from "./projectsApi";
import { personName } from "./taskApi";

interface TaskCreateNotesProps {
  project: ProjectSummary;
  // The chosen responsible team, or null before the user chooses one.
  team: { name: string } | null;
}

// Packet 076 (KX-06, AC-17, AC-07): the notes of an operational task from a team board.
export function OperationalNotes({ team }: { team: { name: string } | null }) {
  return (
    <section aria-labelledby="task-notes-heading">
      <h4 id="task-notes-heading">Before you save</h4>
      <ul>
        <li>Origin: Operational. The task belongs to no project.</li>
        <li>{team === null ? "Responsible team: choose a team." : `Responsible team: ${team.name}.`}</li>
        <li>
          {team === null
            ? "Only Contributor members of the responsible team and service administrators can read the task."
            : `Only Contributor members of ${team.name} and service administrators can read the task.`}{" "}
          They must not be suspended. Membership of a retired team does not count.
        </li>
        <li>
          Moving the task into a project needs a service administrator, or the owner of that project who can read
          the task. The project must be open: Planned, Active or On Hold, and not archived.
        </li>
        <li>Portfolio viewers see no operational tasks.</li>
      </ul>
    </section>
  );
}

export function TaskCreateNotes({ project, team }: TaskCreateNotesProps) {
  const restricted = project.visibility === "restricted";
  return (
    <section aria-labelledby="task-notes-heading">
      <h4 id="task-notes-heading">Before you save</h4>
      <ul>
        <li>
          Project: {project.name}. Project owner: {personName(project.owner)}. Moving the task to another project needs a
          service administrator, or a person who owns both projects. Moving the task out of the project to operational
          work needs a service administrator, or the project owner as a member of the responsible team.
          Each project of a move must be open: Planned, Active or On Hold, and not archived.
          The project owner has these rights only as a Contributor or service administrator who is not suspended.
          Membership of a retired team does not count.
        </li>
        <li>
          {team === null ? "Responsible team: choose a team." : `Responsible team: ${team.name}.`}
          {team !== null &&
            restricted &&
            ` Members of ${team.name} can read the task only if they have access to ${project.name}.`}
        </li>
        <li>
          {restricted
            ? `Visibility: restricted. Only Contributors and service administrators who are not suspended can read the task. A Contributor also needs access to ${project.name}: as its owner, by a named grant or through a granted team that is not retired.`
            : "Visibility: organisation. Every Contributor and service administrator who is not suspended can read the task."}
        </li>
        <li>
          Portfolio viewers see no task records. A Portfolio viewer who can read {project.name} sees only its task
          counts.
        </li>
      </ul>
    </section>
  );
}
