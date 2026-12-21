// Packet 043: the project-link control of the task page (AC-15, KX-07).
//
// KX-07: only an actor who can perform the operation sees the control. The server lists the
// choices that the write allows (the options route), and it checks every request again.
// 03-access-control section 2.1 and 01-work-management "Change task project link": before the
// user confirms, the form shows the destination audience and what becomes visible to it.
//
// Packet 077 (spec 065 section b, AT-105): the preview shows the description and the comments of
// the options snapshot, never a hidden body. The move sends the token of the chosen preview. A
// `comments` change purges the cached preview at once, in every tab (`discussionPurge.ts`), and
// an answer to an options request from before the purge changes nothing.
import { type FormEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import { type ApiResult, currentSession, isCurrentSession } from "./api";
import { useDiscussionPurges } from "./discussionPurge";
import { serverTime } from "./TaskActivity";
import {
  type LinkDestination,
  type ProjectLinkOptions,
  type TaskComment,
  type TaskDetail,
  getPreviewComments,
  getProjectLinkOptions,
  linkProject,
  personName,
} from "./taskApi";
import type { Guarded } from "./useTaskPage";

const OPERATIONAL = "operational";

export const LINK_CONFLICT_MESSAGE =
  "This task changed while you chose the project. The current values are shown. " +
  "Check the destination and confirm again.";

// Packet 077: the confirmed preview changed (a comment, the description or the audience).
export const PREVIEW_CHANGED_MESSAGE =
  "What the move makes visible changed. Check the new preview and confirm again.";

const FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  "not-found": "You cannot move this task to that project, or the task or the project is no longer available.",
  conflict: LINK_CONFLICT_MESSAGE,
  invalid: "The project could not be changed.",
};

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

function Preview({ task, options, chosen }: PreviewProps) {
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

// Packet 077 round 2: only a cursor string means that more preview comments follow.
function hasMore(options: ProjectLinkOptions): boolean {
  return typeof options.comments_next_cursor === "string";
}

// The token of the chosen preview: a project, or operational work (null without detach).
function tokenOf(options: ProjectLinkOptions, chosen: string): string | null {
  if (chosen === OPERATIONAL) {
    return options.detach_preview_token;
  }
  return options.destinations.find((item) => item.project.id === chosen)?.preview_token ?? null;
}

interface TaskProjectLinkProps {
  task: TaskDetail;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  // Round 5: the not-found purge of the page, run only for a current answer
  lose: () => void;
  report: (notice: string, alert: string) => void;
}

export function TaskProjectLink(props: TaskProjectLinkProps) {
  const { task, busy, csrfToken, request, write, lose, report } = props;
  // Round 3: each answer keeps the task load that asked for it (`load`, the task object of that
  // load). The preview and the confirmation use only an answer of the current load.
  // Packet 077 round 2: `complete` is false while later pages of the preview comments load. The
  // move waits until the user can see every comment that becomes visible (AT-105).
  const [answer, setAnswer] = useState<{ data: ProjectLinkOptions; load: TaskDetail; complete: boolean } | null>(
    null,
  );
  const purges = useDiscussionPurges();
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState("");
  const [pending, setPending] = useState(false);
  const loads = useRef(0);

  // Round 2: the choices depend on ownership, memberships and grants too, which the task fields
  // do not show. So they reload after every load of the task: the first load, a focus reload and
  // the reload after each write answer. Each answer belongs to the load that asked for it, and an
  // older answer changes nothing. The shown choices stay until the newer answer arrives.
  // Round 4 (PM-84 A): a failed move asks again for the current task, after it cleared the list.
  const [refresh, setRefresh] = useState(0);
  // Packet 077 (AC-29 rules 3 and 4): a purge of the discussion drops the preview at once. An
  // answer in flight belongs to an older load and changes nothing. A new load follows.
  useEffect(
    () =>
      purges.subscribe((purged) => {
        if (purged === task.id) {
          loads.current += 1;
          setAnswer(null);
          // Round 4: a new load only while the task has a confirmed subscription.
          if (purges.canShowDiscussion(task.id)) {
            setRefresh((value) => value + 1);
          }
        }
      }),
    [purges, task.id],
  );
  useEffect(() => {
    const load = ++loads.current;
    // Round 4: the one rule of `DiscussionPurges`. No load without a confirmed subscription, and
    // no answer applies after the confirmation ends.
    const stale = () => load !== loads.current || !purges.canShowDiscussion(task.id);
    if (stale()) {
      setAnswer(null);
      return;
    }
    void (async () => {
      // Round 5: the 404 purge of the page runs only after the freshness check, so a late 404
      // of an older request changes nothing.
      const result = await request(() => getProjectLinkOptions(task.id, "background"), false);
      if (result === null || stale()) {
        return; // the page closed, or a newer load asked again
      }
      if (result.kind === "not-found") {
        lose();
        return;
      }
      // A denied or failed list shows no control. The server still checks every request.
      if (result.kind !== "ok") {
        setAnswer(null);
        return;
      }
      let data = result.data;
      setAnswer({ data, load: task, complete: !hasMore(data) });
      // Packet 077 round 2 (AT-105): the later pages of the preview comments, oldest first. Each
      // page is bound to the revisions of the tokens. A change gives 409, and the preview loads
      // again. Another failure shows no control.
      while (hasMore(data)) {
        const cursor = String(data.comments_next_cursor);
        const page = await request(() => getPreviewComments(task.id, cursor, "background"), false);
        if (page === null || stale()) {
          return;
        }
        if (page.kind === "not-found") {
          lose();
          return;
        }
        if (page.kind !== "ok") {
          loads.current += 1;
          setAnswer(null);
          if (page.kind === "conflict") {
            setRefresh((value) => value + 1);
          }
          return;
        }
        data = {
          ...data,
          comments: [...data.comments, ...page.data.items],
          comment_total: page.data.total,
          comments_next_cursor: page.data.next_cursor,
        };
        setAnswer({ data, load: task, complete: !hasMore(data) });
      }
    })();
  }, [request, task, refresh, purges, lose]);

  const options = answer?.data ?? null;
  // Round 3 (AC-15, section 2.1): after a task reload, the shown list can belong to an older
  // load, for example before another tab changed the team. Its audience is then not the audience
  // of the move that the current revision would make, so the preview and the confirmation wait.
  const current = answer !== null && answer.load === task;
  const complete = answer?.complete === true;
  const choices = options === null ? [] : options.destinations;
  const canDetach = options?.detach === true;
  if (options === null || (!canDetach && choices.length === 0)) {
    return null;
  }
  const valid = (chosen === OPERATIONAL && canDetach) || choices.some((item) => item.project.id === chosen);
  const token = tokenOf(options, chosen);

  const close = () => {
    setOpen(false);
    setChosen("");
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending || !valid || !current || !complete || token === null) {
      return;
    }
    setPending(true);
    report("", "");
    const target = chosen === OPERATIONAL ? null : chosen;
    // Packet 051 round 3: the options reload after a failure runs only in the session of the write.
    const session = currentSession();
    // Packet 030 round 2: a 404 here is also the denial of the move (DEC-37.8), so it does not
    // purge. The reload after the answer decides whether the task is still readable.
    const result = await write(
      // Round 2: the revision of the options snapshot, which the token binds.
      () => linkProject(task.id, options.detail_revision, target, token, csrfToken()),
      false,
    );
    setPending(false);
    if (result === null || result.kind === "signed-out") {
      return;
    }
    if (result.kind === "ok") {
      close();
      report("Project changed.", "");
      return;
    }
    // Round 2: the page shows the answer, so it stays when the refreshed choices hide the form.
    const changed = result.kind === "conflict" && result.problem === "link_preview_changed";
    report("", changed ? PREVIEW_CHANGED_MESSAGE : (FAILURES[result.kind] ?? "The move failed. Try again."));
    // Round 4 (PM-84 A): the reload after the failure can fail too, and then the task and its
    // list stay the same objects. So the list goes now, an answer still in flight is dropped,
    // and nothing shows until a new options load for the current task succeeds.
    loads.current += 1;
    setAnswer(null);
    if (isCurrentSession(session)) {
      setRefresh((value) => value + 1);
    }
  };

  if (!open) {
    return (
      <Button
        variant="outline"
        type="button"
        disabled={busy}
        onClick={() => {
          report("", "");
          setOpen(true);
        }}
      >
        Change project
      </Button>
    );
  }
  return (
    <form className="panel" aria-label="Change project" onSubmit={(event) => void submit(event)}>
      {pending && <p role="status">Moving the task.</p>}
      <div className="field">
        <label htmlFor="link-destination">Move to</label>
        <NativeSelect
          id="link-destination"
          value={chosen}
          disabled={pending}
          onChange={(event) => setChosen(event.target.value)}
        >
          <option value="">Choose a destination</option>
          {canDetach && <option value={OPERATIONAL}>Operational (no project)</option>}
          {choices.map((item) => (
            <option key={item.project.id} value={item.project.id}>
              {item.project.name} ({item.project.display_id})
            </option>
          ))}
        </NativeSelect>
      </div>
      {options.total > choices.length && (
        <p>The list shows the first {choices.length} of {options.total} projects.</p>
      )}
      {!current && <p role="status">The choices are being refreshed.</p>}
      {valid && current && <Preview task={task} options={options} chosen={chosen} />}
      {valid && current && !complete && <p role="status">Loading the comments of the preview.</p>}
      <div className="actions">
        <Button type="submit" disabled={pending || busy || !valid || !current || !complete}>
          Move task
        </Button>
        <Button variant="outline" type="button" disabled={pending} onClick={close}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
