// Packet 082 (spec 065 section b, KX-07, CO-01, AC-09): the Discussion section of the task page,
// after the description and before the activity. Oldest first, with "Show more comments" at the
// end (DEC-52.4). A Contributor or administrator adds a comment. The author edits their own
// comment. An administrator hides and unhides. An ordinary reader sees a placeholder for a hidden
// comment. Each write shows pending, saved, denied and conflict states (KX-07), and the server
// decides every request (AC-28).
//
// Unsaved text (RT-03): a refetch of the discussion never removes the text of the add box or of an
// open edit. Both forms stay mounted, so a live change does not move focus or interrupt input. The
// RT-03 exception for unreadable data: an edit closes and its text goes when the comment is hidden
// or gone. The page purge (AC-29) and the end of the session unmount the section with every draft.
import { type RefObject, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type Me, canWrite } from "./api";
import { CommentForm, localError } from "./CommentForm";
import { addComment, editComment, isComment, setCommentHidden } from "./commentsApi";
import { DiscussionComment } from "./DiscussionComment";
import { useDiscussionPurges } from "./discussionPurge";
import { type FieldErrors, fieldErrors } from "./fieldErrors";
import type { TaskComment, TaskDetail } from "./taskApi";
import { useDiscussion } from "./useDiscussion";
import type { Guarded } from "./useTaskPage";

export const EDIT_CONFLICT =
  "This comment changed while you edited it. The current text is shown. Your text is kept. " +
  "Save again to replace the current text.";
export const EDIT_HIDDEN = "An administrator hid this comment. The edit closed and its unsaved text was discarded.";
export const EDIT_GONE = "This comment can no longer be edited. The edit closed and its unsaved text was discarded.";
export const SAVE_FAILED = "The comment was not saved. Try again.";

const DENIED: Record<"add" | "edit" | "moderate", string> = {
  add: "You cannot comment on this task. The task is possibly closed, or your access changed.",
  edit: "You cannot edit this comment. The task is possibly closed, or your access changed.",
  moderate: "Only service administrators can hide and unhide comments.",
};

type WriteKind = keyof typeof DENIED;

// The message of a refused write. Null for a sign-out (the app shell handles it).
function refusal(result: ApiResult<unknown>, kind: WriteKind): string | null {
  switch (result.kind) {
    case "signed-out":
      return null;
    case "forbidden":
      return DENIED[kind];
    case "not-found":
      return kind === "add" ? "The discussion is not available." : "This comment is not available.";
    case "invalid":
      return "The comment was not saved. Check the text.";
    default:
      return SAVE_FAILED; // also 428 and every other failure
  }
}

interface EditState {
  comment: Pick<TaskComment, "id" | "revision" | "author" | "created_at" | "edited_at" | "hidden" | "moderation">;
  text: string;
  errors: string[] | undefined;
  // The current text of a 409 `revision_conflict`. A purge of the discussion removes it.
  current: string | null;
}

// The fields of a comment that an open edit keeps. The body stays out of it.
function editOf(comment: TaskComment, text: string): EditState {
  const { id, revision, author, created_at, edited_at, hidden, moderation } = comment;
  return { comment: { id, revision, author, created_at, edited_at, hidden, moderation }, text, errors: undefined, current: null };
}

function bodyErrors(result: ApiResult<unknown>): string[] | undefined {
  if (result.kind !== "invalid") {
    return undefined;
  }
  const errors: FieldErrors = fieldErrors(result.items, ["body"]);
  return Object.values(errors).flat();
}

interface TaskDiscussionProps {
  task: TaskDetail;
  me: Me;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  reloadPage: () => void;
}

export function TaskDiscussion(props: TaskDiscussionProps) {
  const { task, me, busy, csrfToken, request, write, reloadPage } = props;
  const discussion = useDiscussion(task.id, request, reloadPage);
  const [draft, setDraft] = useState("");
  const [addErrors, setAddErrors] = useState<string[] | undefined>();
  const [pending, setPending] = useState<string | null>(null);
  const [editing, setEditing] = useState<EditState | null>(null);
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  const [focusKey, setFocusKey] = useState<string | null>(null);
  const section = useRef<HTMLElement>(null);
  const addBox = useRef<HTMLTextAreaElement>(null);
  const editBox = useRef<HTMLTextAreaElement>(null);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const writer = canWrite(me.role);
  const admin = me.role === "service_administrator";
  const comments = discussion.comments;
  useClosedEdit(comments, editing, setEditing, setAlert);
  useFocus(section, focusKey, setFocusKey, comments);
  useKeptFocus(task.id, section, setFocusKey);

  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
  };

  // One write of the discussion. `done` runs for an ok answer. Returns the answer, or null when the
  // page closed, another write runs or the section unmounted.
  const run = async (key: string, call: () => Promise<ApiResult<TaskComment>>) => {
    setPending(key);
    const result = await write(call, false);
    if (!mounted.current) {
      return null;
    }
    setPending(null);
    if (result?.kind === "ok") {
      discussion.refresh();
    }
    return result;
  };

  const submitAdd = async () => {
    const local = localError(draft);
    if (local !== null) {
      setAddErrors([local]);
      return;
    }
    report("", "");
    setAddErrors(undefined);
    const result = await run("add", () => addComment(task.id, draft, csrfToken()));
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      setDraft("");
      report("Comment added.", "");
      setFocusKey("add");
      return;
    }
    setAddErrors(bodyErrors(result));
    setAlert(refusal(result, "add") ?? "");
  };

  const submitEdit = async () => {
    if (editing === null) {
      return;
    }
    const local = localError(editing.text);
    if (local !== null) {
      setEditing({ ...editing, errors: [local] });
      return;
    }
    report("", "");
    const { id, revision } = editing.comment;
    const result = await run("edit", () => editComment(id, revision, editing.text, csrfToken()));
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      setEditing(null);
      report("Comment saved.", "");
      setFocusKey(`${id}:edit`);
      return;
    }
    applyEditFailure(result, editing, setEditing, setAlert);
  };

  const moderate = async (comment: TaskComment, hidden: boolean) => {
    report("", "");
    const result = await run(`moderate:${comment.id}`, () => setCommentHidden(comment.id, hidden, csrfToken()));
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      report(hidden ? "Comment hidden." : "Comment unhidden.", "");
      setFocusKey(`${comment.id}:${hidden ? "unhide" : "hide"}`);
      return;
    }
    setAlert(refusal(result, "moderate") ?? "");
  };

  const startEdit = (comment: TaskComment) => {
    report("", "");
    setEditing(editOf(comment, comment.body ?? ""));
    setFocusKey("edit");
  };

  const cancelEdit = () => {
    const id = editing?.comment.id;
    setEditing(null);
    setFocusKey(id === undefined ? null : `${id}:edit`);
  };

  const shown: TaskComment[] =
    comments?.kind === "ok" ? comments.data.items : editing === null ? [] : [{ ...editing.comment, task_id: task.id, body: null }];
  const editable = (comment: TaskComment) =>
    writer && !task.archived && !comment.hidden && comment.author.id === me.id && editing === null;

  return (
    <section ref={section} className="discussion" aria-labelledby="discussion-heading">
      <h3 id="discussion-heading">Discussion</h3>
      <DiscussionState discussion={discussion} />
      {shown.length > 0 && (
        <ol className="comments" role="list" aria-label="Comments">
          {shown.map((comment) =>
            editing?.comment.id === comment.id ? (
              <DiscussionComment key={comment.id} comment={comment} controls={null} reveal={admin}>
                {editing.current !== null && <p className="task-description">Current text: {editing.current}</p>}
                <CommentForm
                  label="Edit comment"
                  submitLabel="Save comment"
                  text={editing.text}
                  onText={(text) => setEditing({ ...editing, text, errors: undefined })}
                  onSubmit={() => void submitEdit()}
                  onCancel={cancelEdit}
                  pending={pending === "edit"}
                  busy={busy}
                  errors={editing.errors}
                  box={editBox}
                  focusKey="edit"
                />
              </DiscussionComment>
            ) : (
              <DiscussionComment
                key={comment.id}
                comment={comment}
                reveal={admin}
                controls={{
                  canEdit: editable(comment),
                  canModerate: admin,
                  busy: busy || pending !== null,
                  onEdit: () => startEdit(comment),
                  onHidden: (hidden) => void moderate(comment, hidden),
                }}
              />
            ),
          )}
        </ol>
      )}
      {comments?.kind === "ok" && comments.data.next_cursor !== null && (
        <Button
          variant="outline"
          type="button"
          data-focus="more"
          disabled={discussion.loadingMore}
          onClick={() => void discussion.loadMore()}
        >
          Show more comments
        </Button>
      )}
      <p role="status">{notice}</p>
      {alert !== "" && <p role="alert">{alert}</p>}
      {writer && !task.archived && (
        <CommentForm
          label="Add a comment"
          submitLabel="Add comment"
          text={draft}
          onText={(text) => {
            setDraft(text);
            setAddErrors(undefined);
          }}
          onSubmit={() => void submitAdd()}
          pending={pending === "add"}
          busy={busy}
          errors={addErrors}
          box={addBox}
          focusKey="add"
        />
      )}
    </section>
  );
}

// The state line of the list: held or loading, failed, empty, or the comment count.
function DiscussionState({ discussion }: { discussion: ReturnType<typeof useDiscussion> }) {
  const { comments } = discussion;
  if (comments === null) {
    return <p role="status">Loading the discussion.</p>;
  }
  if (comments.kind === "not-found") {
    return <p role="alert">The discussion is not available.</p>;
  }
  if (comments.kind !== "ok") {
    return comments.kind === "signed-out" ? null : <p role="alert">The discussion could not be loaded.</p>;
  }
  const { items, total } = comments.data;
  if (total === 0) {
    return <p>No comments yet.</p>;
  }
  return <p>{items.length < total ? `${items.length} of ${total} comments are shown.` : `${total} comments.`}</p>;
}

function applyEditFailure(
  result: ApiResult<TaskComment>,
  editing: EditState,
  setEditing: (next: EditState | null) => void,
  setAlert: (alert: string) => void,
) {
  if (result.kind === "conflict" && result.problem === "comment_hidden") {
    setEditing(null);
    setAlert(EDIT_HIDDEN);
    return;
  }
  if (result.kind === "conflict" && isComment(result.current, editing.comment.id)) {
    const fresh = editOf(result.current, editing.text);
    setEditing({ ...fresh, current: result.current.body });
    setAlert(EDIT_CONFLICT);
    return;
  }
  setEditing({ ...editing, errors: bodyErrors(result) });
  setAlert(refusal(result, "edit") ?? "");
}

// RT-03 exception: an open edit closes when the refetched list shows its comment hidden, or a
// complete list does not hold it. A purge also drops the current text of a conflict.
function useClosedEdit(
  comments: ApiResult<{ items: TaskComment[]; next_cursor: string | null }> | null,
  editing: EditState | null,
  setEditing: (next: EditState | null) => void,
  setAlert: (alert: string) => void,
) {
  useEffect(() => {
    if (editing === null) {
      return;
    }
    if (comments === null) {
      if (editing.current !== null) {
        setEditing({ ...editing, current: null });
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
    }
  }, [comments, editing, setEditing, setAlert]);
}

// AT-31: focus after each action. The target is a control or a comment, by its `data-focus` key.
// When the control is gone (for example the comment is hidden to the reader), the comment gets it.
function useFocus(
  section: RefObject<HTMLElement | null>,
  focusKey: string | null,
  setFocusKey: (key: string | null) => void,
  comments: unknown,
) {
  useEffect(() => {
    if (focusKey === null || section.current === null) {
      return;
    }
    const scope = section.current;
    const item = focusKey.includes(":") ? `${focusKey.split(":")[0]}:item` : focusKey;
    const target =
      scope.querySelector<HTMLElement>(`[data-focus="${focusKey}"]`) ??
      (comments !== null ? scope.querySelector<HTMLElement>(`[data-focus="${item}"]`) : null);
    if (target !== null) {
      target.focus();
      setFocusKey(null);
    }
  }, [section, focusKey, setFocusKey, comments]);
}

// AT-31 (C, DEC-47.7): a live change does not move focus. A purge removes the list at once, so the
// key of a focused control of the list is kept, and `useFocus` returns focus to it after the load.
function useKeptFocus(taskId: string, section: RefObject<HTMLElement | null>, setFocusKey: (key: string) => void) {
  const purges = useDiscussionPurges();
  useEffect(
    () =>
      purges.subscribe((purged) => {
        const active = document.activeElement;
        const key = active instanceof HTMLElement ? active.dataset.focus : undefined;
        if (purged === taskId && key !== undefined && section.current?.contains(active) === true) {
          setFocusKey(key);
        }
      }),
    [purges, taskId, section, setFocusKey],
  );
}
