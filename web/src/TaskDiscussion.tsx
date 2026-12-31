// Packet 082 (spec 065 section b, KX-07, CO-01, AC-09): the Discussion section of the task page,
// after the description and before the activity. Oldest first, with Load more at the end
// (DEC-52.4). A Contributor or administrator adds a comment. The author edits their own comment. An
// administrator hides and unhides. An ordinary reader sees a placeholder for a hidden comment. The
// writes are in useDiscussionWrites.ts, the focus rules in useDiscussionFocus.ts.
//
// Unsaved text (RT-03): a refetch of the discussion never removes the text of the add box or of an
// open edit. Both forms stay mounted, so a live change does not move focus or interrupt input. The
// RT-03 exception for unreadable data: an edit closes and its text goes when the comment is hidden
// or gone. The page purge (AC-29) and the end of the session unmount the section with every draft.
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type Me, canWrite } from "./api";
import { CommentForm } from "./CommentForm";
import { DiscussionComment } from "./DiscussionComment";
import { type Page, type TaskComment, type TaskDetail, effectivelyArchived } from "./taskApi";
import { type Discussion, useDiscussion } from "./useDiscussion";
import { useDiscussionFocus } from "./useDiscussionFocus";
import { EDIT_GONE, EDIT_HIDDEN, type EditState, useDiscussionWrites } from "./useDiscussionWrites";
import type { Guarded } from "./useTaskPage";

export { EDIT_CONFLICT, EDIT_GONE, EDIT_HIDDEN, SAVE_FAILED } from "./useDiscussionWrites";

export const LOAD_MORE = "Load more comments";

interface TaskDiscussionProps {
  task: TaskDetail;
  me: Me;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  reloadPage: () => void;
}

type Writes = ReturnType<typeof useDiscussionWrites>;

export function TaskDiscussion(props: TaskDiscussionProps) {
  const { task, me, busy, csrfToken, request, write, reloadPage } = props;
  const discussion = useDiscussion(task.id, request, reloadPage);
  const section = useRef<HTMLElement>(null);
  const focus = useDiscussionFocus(task.id, section, discussion.comments);
  const admin = me.role === "service_administrator";
  const writes = useDiscussionWrites({ taskId: task.id, write, csrfToken, refresh: discussion.refresh, focus, reveal: admin });
  useClosedEdit(discussion.comments, writes, focus);
  const loadMore = async () => {
    const first = await discussion.loadMore();
    focus(first === null ? "more" : `${first}:item`, "alert");
  };
  // Round 4: Try again loads the list again. Focus stays on Try again while the load fails, and
  // goes to the heading of the section after a load that works.
  const retry = async () => {
    await discussion.refresh();
    focus("retry", "heading");
  };
  return (
    <section ref={section} className="discussion" aria-labelledby="discussion-heading">
      <h3 id="discussion-heading" data-focus="heading" tabIndex={-1}>
        Discussion
      </h3>
      <DiscussionState comments={discussion.comments} stale={discussion.stale} onRetry={() => void retry()} />
      <CommentList task={task} me={me} busy={busy} comments={discussion.comments} writes={writes} />
      <LoadMore discussion={discussion} onPress={() => void loadMore()} />
      <p role="status">{writes.notice}</p>
      {writes.alert !== "" && (
        <p role="alert" data-focus="alert" tabIndex={-1}>
          {writes.alert}
        </p>
      )}
      {/* Packet 157 (LIF-03): no new comment on a task of an archived project either */}
      {canWrite(me.role) && !effectivelyArchived(task) && <AddForm writes={writes} busy={busy} />}
    </section>
  );
}

// Round 5: split from TaskDiscussion with no change of behaviour.
function LoadMore({ discussion, onPress }: { discussion: Discussion; onPress: () => void }) {
  const { comments } = discussion;
  if (comments?.kind !== "ok" || comments.data.next_cursor === null) {
    return null;
  }
  return (
    <Button variant="outline" type="button" data-focus="more" disabled={discussion.loadingMore} onClick={onPress}>
      {LOAD_MORE}
    </Button>
  );
}

function AddForm({ writes, busy }: { writes: Writes; busy: boolean }) {
  return (
    <CommentForm
      label="Add a comment"
      submitLabel="Add comment"
      text={writes.draft}
      onText={writes.typeDraft}
      onSubmit={() => void writes.submitAdd()}
      pending={writes.pending === "add"}
      busy={busy}
      errors={writes.addErrors}
      focusKey="add"
    />
  );
}

interface CommentListProps {
  task: TaskDetail;
  me: Me;
  busy: boolean;
  comments: Discussion["comments"];
  writes: Writes;
}

// The comments. While a refetch runs, only an open edit shows, with the same key, so its text box
// stays mounted and keeps focus. Round 3, finding 3: an open edit whose comment is not in the
// loaded pages (a refetch loads at most 200) shows after them, so the form never disappears.
function CommentList({ task, me, busy, comments, writes }: CommentListProps) {
  const { editing } = writes;
  const items = comments?.kind === "ok" ? comments.data.items : [];
  const missing = editing !== null && !items.some((item) => item.id === editing.comment.id);
  const shown: TaskComment[] = missing ? [...items, { ...editing.comment, task_id: task.id, body: null }] : items;
  if (shown.length === 0) {
    return null;
  }
  const admin = me.role === "service_administrator";
  const editable = (comment: TaskComment) =>
    canWrite(me.role) && !effectivelyArchived(task) && !comment.hidden && comment.author.id === me.id && editing === null;
  return (
    <ol className="comments" role="list" aria-label="Comments">
      {shown.map((comment) =>
        editing?.comment.id === comment.id ? (
          <DiscussionComment key={comment.id} comment={comment} controls={null} reveal={admin}>
            <OpenEdit editing={editing} busy={busy} writes={writes} />
          </DiscussionComment>
        ) : (
          <DiscussionComment
            key={comment.id}
            comment={comment}
            reveal={admin}
            controls={{
              canEdit: editable(comment),
              canModerate: admin,
              busy: busy || writes.pending !== null,
              onEdit: () => writes.startEdit(comment),
              onHidden: (hidden) => void writes.moderate(comment, hidden),
            }}
          />
        ),
      )}
    </ol>
  );
}

function OpenEdit({ editing, busy, writes }: { editing: EditState; busy: boolean; writes: Writes }) {
  return (
    <>
      {editing.current !== null && <p className="task-description">Current text: {editing.current}</p>}
      <CommentForm
        label="Edit comment"
        submitLabel="Save comment"
        text={editing.text}
        onText={writes.typeEdit}
        onSubmit={() => void writes.submitEdit()}
        onCancel={writes.cancelEdit}
        pending={writes.pending === "edit"}
        busy={busy}
        errors={editing.errors}
        focusKey="edit"
      />
    </>
  );
}

// Round 2: the singular for one comment.
function countText(shown: number, total: number): string {
  if (shown < total) {
    return `${shown} of ${total} ${total === 1 ? "comment" : "comments"} ${shown === 1 ? "is" : "are"} shown.`;
  }
  return total === 1 ? "1 comment." : `${total} comments.`;
}

export const LOAD_FAILED = "The discussion could not be loaded.";
export const RELOAD_FAILED = "The discussion did not reload. The comments shown can be out of date.";

// Round 4: a failed load or reload gives a message and Try again.
function Failure({ text, onRetry }: { text: string; onRetry: () => void }) {
  return (
    <div className="actions">
      <p role="alert" data-focus="alert" tabIndex={-1}>
        {text}
      </p>
      <Button variant="outline" type="button" data-focus="retry" onClick={onRetry}>
        Try again
      </Button>
    </div>
  );
}

interface StateProps {
  comments: Discussion["comments"];
  stale: boolean;
  onRetry: () => void;
}

// The state line of the list: held or loading, failed, empty, or the comment count.
function DiscussionState({ comments, stale, onRetry }: StateProps) {
  if (comments === null) {
    return <p role="status">Loading the discussion.</p>;
  }
  if (comments.kind === "signed-out") {
    return null;
  }
  if (comments.kind === "not-found") {
    return (
      <p role="alert" data-focus="alert" tabIndex={-1}>
        The discussion is not available.
      </p>
    );
  }
  if (comments.kind !== "ok") {
    return <Failure text={LOAD_FAILED} onRetry={onRetry} />;
  }
  const { items, total } = comments.data;
  return (
    <>
      <p>{total === 0 ? "No comments yet." : countText(items.length, total)}</p>
      {stale && <Failure text={RELOAD_FAILED} onRetry={onRetry} />}
    </>
  );
}

export const EDIT_CLOSED_UNCHANGED = "The discussion changed, so the edit with no changes closed.";

// RT-03 exception: an open edit closes when the refetched list shows its comment hidden, or a
// complete list does not hold it. Focus goes to the message. A purge also drops the current text
// of a conflict and the opened body. Round 3, finding 2: a purge closes an edit whose text still
// equals the opened body, so the box never shows a body that a hide made unreadable. Changed text
// stays as unsaved input (RT-03).
function useClosedEdit(
  comments: ApiResult<Page<TaskComment>> | null,
  writes: Pick<Writes, "editing" | "setEditing" | "setAlert" | "report">,
  focus: (key: string, fallback?: "item" | "alert") => void,
) {
  const { editing, setEditing, setAlert, report } = writes;
  useEffect(() => {
    if (editing === null) {
      return;
    }
    if (comments === null) {
      if (editing.opened !== null && editing.text === editing.opened) {
        const inEdit = document.activeElement?.getAttribute("data-focus") === "edit";
        setEditing(null);
        report(EDIT_CLOSED_UNCHANGED, "");
        if (inEdit) {
          focus(`${editing.comment.id}:edit`);
        }
      } else if (editing.current !== null || editing.opened !== null) {
        setEditing({ ...editing, current: null, opened: null });
      }
      return;
    }
    if (comments.kind !== "ok") {
      return;
    }
    const found = comments.data.items.find((item) => item.id === editing.comment.id);
    if (found?.hidden === true || (found === undefined && comments.data.next_cursor === null)) {
      setEditing(null);
      setAlert(found === undefined ? EDIT_GONE : EDIT_HIDDEN);
      focus("alert");
    }
  }, [comments, editing, setEditing, setAlert, report, focus]);
}
