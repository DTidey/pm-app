// Packet 082 (CO-01, AC-09, AT-29): one comment of the Discussion section. Plain text, with the
// author, the server time and the "Edited" marker (CO-01 P). An ordinary reader gets a placeholder
// for a hidden comment: the author and the time, never a body (AC-27 rule 10). An administrator
// sees the retained body marked "Hidden", with the moderation actor and time (AT-29 P). The text
// renders as text, never as HTML.
import type { ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import { serverTime } from "./TaskActivity";
import { type TaskComment, personName } from "./taskApi";

export const HIDDEN_PLACEHOLDER = "An administrator hid this comment.";

// What the reader can do with this comment. The server checks every request again.
export interface CommentControls {
  canEdit: boolean;
  canModerate: boolean;
  busy: boolean;
  onEdit: () => void;
  onHidden: (hidden: boolean) => void;
}

// Round 2 hardening: administrators only (AT-29). An ordinary answer never holds it.
function Moderation({ comment }: { comment: TaskComment }) {
  if (comment.moderation === null) {
    return null;
  }
  const { hidden_by: by, hidden_at: at } = comment.moderation;
  const prefix = comment.hidden ? "Hidden by" : "Last hidden by";
  return (
    <p className="comment-moderation">
      {prefix} {personName(by)}, <time dateTime={at}>{serverTime(at)}</time>
    </p>
  );
}

function Actions({ comment, controls, label }: { comment: TaskComment; controls: CommentControls; label: string }) {
  if (!controls.canEdit && !controls.canModerate) {
    return null;
  }
  const hide = !comment.hidden;
  return (
    <div className="actions">
      {controls.canEdit && (
        <Button
          variant="outline"
          type="button"
          data-focus={`${comment.id}:edit`}
          aria-label={`Edit the comment of ${label}`}
          disabled={controls.busy}
          onClick={controls.onEdit}
        >
          Edit
        </Button>
      )}
      {controls.canModerate && (
        <Button
          variant="outline"
          type="button"
          data-focus={`${comment.id}:${hide ? "hide" : "unhide"}`}
          aria-label={`${hide ? "Hide" : "Unhide"} the comment of ${label}`}
          disabled={controls.busy}
          onClick={() => controls.onHidden(hide)}
        >
          {hide ? "Hide" : "Unhide"}
        </Button>
      )}
    </div>
  );
}

// The author, the time and the markers. `children` replaces the body (the edit form).
export function DiscussionComment({
  comment,
  controls,
  reveal,
  children,
}: {
  comment: TaskComment;
  controls: CommentControls | null;
  // True for an administrator: the retained body of a hidden comment shows (AC-09).
  reveal: boolean;
  children?: ReactNode;
}) {
  // A hidden body shows only to an administrator, also when an answer holds one.
  const body = comment.hidden && !reveal ? null : comment.body;
  const author = personName(comment.author);
  const label = `${author}, ${serverTime(comment.created_at)}`;
  return (
    <li className="comment" data-focus={`${comment.id}:item`} tabIndex={-1}>
      <p className="comment-meta">
        <span className="comment-author">{author}</span>{" "}
        <time dateTime={comment.created_at}>{serverTime(comment.created_at)}</time>{" "}
        {comment.edited_at !== null && <Badge>Edited</Badge>} {comment.hidden && <Badge>Hidden</Badge>}
      </p>
      {children ?? (
        <>
          {body === null ? (
            <p className="comment-placeholder">{HIDDEN_PLACEHOLDER}</p>
          ) : (
            <p className="task-description">{body}</p>
          )}
          {reveal && <Moderation comment={comment} />}
          {controls !== null && <Actions comment={comment} controls={controls} label={label} />}
        </>
      )}
    </li>
  );
}
