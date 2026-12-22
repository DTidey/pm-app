// Packet 043 and packet 077 (AT-105): the preview of a project-link change. It shows who reads
// the task after the move, the description and the comments of the options snapshot. A hidden
// comment is a placeholder. Round 6: split from the form in TaskProjectLink.tsx.
import { serverTime } from "./TaskActivity";
import {
  type LinkDestination,
  type ProjectLinkOptions,
  type TaskComment,
  type TaskDetail,
  personName,
} from "./taskApi";

function names(items: { name: string }[]): string {
  return items.map((item) => (item.name === "" ? "Unnamed user" : item.name)).join(", ");
}

// The people who read the task after the move. The server leaves out everyone who reads no task:
// Portfolio viewers and suspended people (AC-02, AC-04), and the members of a retired team
// (DEC-32.1). A null team or owner is such a case.
function Audience({ destination, team }: { destination: LinkDestination | null; team: { name: string } | null }) {
  if (destination === null) {
    return (
      <ul>
        {team !== null && <li>Contributor members of {team.name}</li>}
        <li>Service administrators</li>
      </ul>
    );
  }
  if (destination.visibility === "organisation") {
    return (
      <ul>
        <li>All Contributors and service administrators (organisation visibility)</li>
      </ul>
    );
  }
  return (
    <ul>
      {destination.owner !== null && <li>The owner: {personName(destination.owner)}</li>}
      {destination.people.length > 0 && <li>People with access: {names(destination.people)}</li>}
      {destination.teams.length > 0 && <li>Contributor members of the teams: {names(destination.teams)}</li>}
      <li>Service administrators</li>
    </ul>
  );
}

interface PreviewProps {
  task: TaskDetail;
  options: ProjectLinkOptions;
  chosen: string;
}

// Packet 077 (AT-105, AC-27 rule 10): a hidden comment shows as a placeholder. The body is not
// shown, also when an answer holds one.
function PreviewComment({ comment }: { comment: TaskComment }) {
  const edited = comment.edited_at !== null && !comment.hidden ? " (edited)" : "";
  return (
    <li>
      <p>
        {personName(comment.author)}, {serverTime(comment.created_at)}
        {edited}
      </p>
      {comment.hidden ? (
        <p>Hidden comment.</p>
      ) : (
        <p className="task-description">{comment.body}</p>
      )}
    </li>
  );
}

function PreviewComments({ options }: { options: ProjectLinkOptions }) {
  if (options.comment_total === 0) {
    return <p>No comments.</p>;
  }
  return (
    <>
      <p>Comments that become visible:</p>
      <ul aria-label="Comments that become visible">
        {options.comments.map((comment) => (
          <PreviewComment key={comment.id} comment={comment} />
        ))}
      </ul>
      {options.comment_total > options.comments.length && (
        <p>
          {options.comments.length} of {options.comment_total} comments are loaded.
        </p>
      )}
    </>
  );
}

export function Preview({ task, options, chosen }: PreviewProps) {
  const destination = options.destinations.find((item) => item.project.id === chosen) ?? null;
  return (
    <section aria-labelledby="link-preview-heading">
      <h4 id="link-preview-heading">Who can read the task after the move</h4>
      <Audience destination={destination} team={options.team} />
      <p>The task description, comments and activity become visible to this audience.</p>
      {task.project !== null && (
        <p>The move removes the task&apos;s values in the custom fields of {task.project.name}.</p>
      )}
      <p>Description that becomes visible:</p>
      <p className="task-description">{options.description ?? "No description."}</p>
      <PreviewComments options={options} />
    </section>
  );
}

