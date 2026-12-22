// Packet 082 (KX-07, CO-01, AC-09): the writes of the Discussion section. Add, edit, hide and
// unhide, each with pending, saved, denied and conflict states. Every write goes through the page
// write guard (one write at a time). After an ok answer the section waits for the refetched list,
// then moves focus (AT-31). After a refusal, focus returns to the box or to the pressed control,
// or to the message when the control is gone. The text stays, except after `comment_hidden`.
import { useEffect, useRef, useState } from "react";

import type { ApiResult } from "./api";
import { localError } from "./CommentForm";
import { addComment, editComment, isComment, setCommentHidden } from "./commentsApi";
import { type FieldErrors, fieldErrors } from "./fieldErrors";
import type { TaskComment } from "./taskApi";
import type { FocusFallback } from "./useDiscussionFocus";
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

export interface EditState {
  comment: Pick<TaskComment, "id" | "revision" | "author" | "created_at" | "edited_at" | "hidden" | "moderation">;
  text: string;
  errors: string[] | undefined;
  // The current text of a 409 `revision_conflict`. A purge of the discussion removes it.
  current: string | null;
  // Round 3: the body that seeded the box. A purge removes it. When the text still equals it, a
  // purge closes the edit, so the box never shows a body that a hide made unreadable.
  opened: string | null;
}

// The fields of a comment that an open edit keeps. The body stays out of it.
function editOf(comment: TaskComment, text: string, opened: string | null = null): EditState {
  const { id, revision, author, created_at, edited_at, hidden, moderation } = comment;
  const kept = { id, revision, author, created_at, edited_at, hidden, moderation };
  return { comment: kept, text, errors: undefined, current: null, opened };
}

function bodyErrors(result: ApiResult<unknown>): string[] | undefined {
  if (result.kind !== "invalid") {
    return undefined;
  }
  const errors: FieldErrors = fieldErrors(result.items, ["body"]);
  return Object.values(errors).flat();
}

export interface WriteContext {
  taskId: string;
  write: Guarded;
  csrfToken: () => string;
  refresh: () => Promise<void>;
  focus: (key: string, fallback?: FocusFallback) => void;
  // True for an administrator: a hidden body can show (AC-09).
  reveal: boolean;
}

// The shared state of the writes: one pending write, the saved notice and the refusal message.
function useRunner(context: WriteContext) {
  const { write, refresh } = context;
  const [pending, setPending] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  const mounted = useRef(true);
  // Round 3: true from the start of a write until its refetched list. A second submit in that
  // window, by any path, sends nothing.
  const active = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
  };
  // One write. After an answer that says the server state changed, it waits for the refetched
  // list: ok, `revision_conflict` (round 3), `comment_hidden` and a `404` (round 6). The page write
  // guard also reads the task again after a `404`. Round 3, finding 1: the write stays pending
  // until then, so no control can send the same write again before the list and the form show the
  // result. Null when the page closed, another write runs or the section unmounted.
  const run = async (key: string, call: () => Promise<ApiResult<TaskComment>>) => {
    if (active.current) {
      return null;
    }
    active.current = true;
    setPending(key);
    try {
      const result = await write(call, false);
      if (mounted.current && result !== null && changedOnServer(result)) {
        await refresh();
      }
      if (!mounted.current) {
        return null;
      }
      setPending(null);
      return result;
    } finally {
      active.current = false;
    }
  };
  return { pending, notice, alert, setAlert, report, run };
}

type Runner = ReturnType<typeof useRunner>;

// Round 6: the answers after which the shown list can be out of date.
function changedOnServer(result: ApiResult<TaskComment>): boolean {
  if (result.kind === "ok" || result.kind === "not-found") {
    return true;
  }
  return result.kind === "conflict" && (result.problem === "revision_conflict" || result.problem === "comment_hidden");
}

// AT-08: add. Focus returns to the box after every answer.
function useAdd(context: WriteContext, runner: Runner) {
  const { taskId, csrfToken, focus } = context;
  const [draft, setDraft] = useState("");
  const [addErrors, setAddErrors] = useState<string[] | undefined>();
  const submitAdd = async () => {
    const local = localError(draft);
    if (local !== null) {
      setAddErrors([local]);
      focus("add", "alert");
      return;
    }
    runner.report("", "");
    setAddErrors(undefined);
    const result = await runner.run("add", () => addComment(taskId, draft, csrfToken()));
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      setDraft("");
      runner.report("Comment added.", "");
    } else {
      setAddErrors(bodyErrors(result));
      runner.setAlert(refusal(result, "add") ?? "");
    }
    focus("add", "alert");
  };
  const typeDraft = (text: string) => {
    setDraft(text);
    setAddErrors(undefined);
  };
  return { draft, addErrors, submitAdd, typeDraft };
}

// AT-08: the author's edit. Focus goes to Edit after a save or Cancel, to the box after a refusal
// and to the message when the edit closed.
function useEdit(context: WriteContext, runner: Runner) {
  const { csrfToken, focus, reveal } = context;
  const [editing, setEditing] = useState<EditState | null>(null);
  // Round 7, finding 2: the edit on screen now. A purge can close or change the edit while a save
  // waits, so an answer reads this, never the edit captured at submit.
  const shown = useRef(editing);
  useEffect(() => {
    shown.current = editing;
  }, [editing]);
  const submitEdit = async () => {
    if (editing === null) {
      return;
    }
    const { id, revision } = editing.comment;
    const update = (change: EditChange) => setEditing((open) => (open?.comment.id === id ? change(open) : open));
    const local = localError(editing.text);
    if (local !== null) {
      update((open) => ({ ...open, errors: [local] }));
      focus("edit", "alert");
      return;
    }
    runner.report("", "");
    const result = await runner.run("edit", () => editComment(id, revision, editing.text, csrfToken()));
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      update(() => null);
      runner.report("Comment saved.", "");
      focus(`${id}:edit`);
      return;
    }
    const open = shown.current?.comment.id === id ? shown.current : null;
    const closed = applyEditFailure(result, open, reveal, update, runner.setAlert);
    focus(closed ? "alert" : "edit", "alert");
  };
  const startEdit = (comment: TaskComment) => {
    runner.report("", "");
    setEditing(editOf(comment, comment.body ?? "", comment.body));
    focus("edit");
  };
  const cancelEdit = () => {
    const id = editing?.comment.id;
    setEditing(null);
    if (id !== undefined) {
      focus(`${id}:edit`);
    }
  };
  const typeEdit = (text: string) => setEditing((open) => (open === null ? null : { ...open, text, errors: undefined }));
  return { editing, setEditing, submitEdit, startEdit, cancelEdit, typeEdit };
}

// AT-08, AT-29: hide and unhide. Focus goes to the control that replaced the pressed one, or back
// to the pressed control after a refusal.
function useModeration(context: WriteContext, runner: Runner) {
  const { csrfToken, focus } = context;
  return async (comment: TaskComment, hidden: boolean) => {
    runner.report("", "");
    const result = await runner.run(`moderate:${comment.id}`, () => setCommentHidden(comment.id, hidden, csrfToken()));
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      runner.report(hidden ? "Comment hidden." : "Comment unhidden.", "");
      focus(`${comment.id}:${hidden ? "unhide" : "hide"}`);
      return;
    }
    runner.setAlert(refusal(result, "moderate") ?? "");
    focus(`${comment.id}:${hidden ? "hide" : "unhide"}`, "alert");
  };
}

export function useDiscussionWrites(context: WriteContext) {
  const runner = useRunner(context);
  return {
    ...runner,
    ...useAdd(context, runner),
    ...useEdit(context, runner),
    moderate: useModeration(context, runner),
  };
}

type EditChange = (open: EditState) => EditState | null;

// Returns true when the edit is closed. `open` is the edit of the saved comment on screen now, or
// null when a purge closed it during the save. Then it stays closed (round 7, finding 2).
function applyEditFailure(
  result: ApiResult<TaskComment>,
  open: EditState | null,
  reveal: boolean,
  update: (change: EditChange) => void,
  setAlert: (alert: string) => void,
): boolean {
  if (result.kind === "conflict" && result.problem === "comment_hidden") {
    update(() => null);
    setAlert(EDIT_HIDDEN);
    return true;
  }
  if (open === null) {
    setAlert(refusal(result, "edit") ?? "");
    return true;
  }
  if (result.kind === "conflict" && isComment(result.current, open.comment.id)) {
    const fresh = result.current;
    // Round 2 hardening: a hidden body shows only to an administrator (AC-09).
    const current = fresh.hidden && !reveal ? null : fresh.body;
    update((now) => ({ ...editOf(fresh, now.text), current }));
    setAlert(EDIT_CONFLICT);
    return false;
  }
  const errors = bodyErrors(result);
  update((now) => ({ ...now, errors }));
  setAlert(refusal(result, "edit") ?? "");
  return false;
}
