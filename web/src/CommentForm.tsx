// Packet 082 (CO-01, DEC-52.13, KX-07): the text box of a new comment and of a comment edit. Plain
// text. The counter counts characters as the server does. The box has no `maxLength`, so a long
// paste is never cut (no silent truncation, AT-37). A body over the limit or a blank body shows an
// error and sends nothing. Explicit Save and Cancel, and a pending state (KX-07).
import { type FormEvent, type RefObject, useId } from "react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

import { COMMENT_MAX, commentLength } from "./commentsApi";
import { FieldError, describedBy } from "./FieldError";

export const BLANK_MESSAGE = "Write a comment before you save it.";

const number = new Intl.NumberFormat("en-GB");

// The error of a body that the server refuses for sure, or null.
export function localError(text: string): string | null {
  if (text.trim() === "") {
    return BLANK_MESSAGE;
  }
  const over = commentLength(text) - COMMENT_MAX;
  return over > 0 ? `The comment is too long. Remove ${number.format(over)} characters.` : null;
}

interface CommentFormProps {
  label: string;
  submitLabel: string;
  text: string;
  onText: (text: string) => void;
  onSubmit: () => void;
  onCancel?: () => void;
  pending: boolean;
  busy: boolean;
  errors: string[] | undefined;
  box: RefObject<HTMLTextAreaElement | null>;
  focusKey: string;
}

export function CommentForm(props: CommentFormProps) {
  const { label, submitLabel, text, onText, onSubmit, onCancel, pending, busy, errors, box, focusKey } = props;
  const id = useId();
  const count = commentLength(text);
  const counterId = `${id}-count`;
  const errorId = `${id}-error`;
  const invalid = describedBy(errorId, errors);
  const describe = [counterId, invalid["aria-describedby"]].filter(Boolean).join(" ");
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSubmit();
  };
  return (
    <form className="comment-form" onSubmit={submit}>
      {pending && <p role="status">Saving.</p>}
      <div className="field">
        <Label htmlFor={`${id}-body`}>{label}</Label>
        <Textarea
          id={`${id}-body`}
          ref={box}
          data-focus={focusKey}
          value={text}
          disabled={pending}
          onChange={(event) => onText(event.target.value)}
          aria-invalid={invalid["aria-invalid"] ?? count > COMMENT_MAX}
          aria-describedby={describe}
        />
        <p id={counterId} className={count > COMMENT_MAX ? "field-error" : "comment-count"}>
          {number.format(count)} of {number.format(COMMENT_MAX)} characters
        </p>
        <FieldError id={errorId} messages={errors} />
      </div>
      <div className="actions">
        <Button type="submit" disabled={pending || busy}>
          {submitLabel}
        </Button>
        {onCancel !== undefined && (
          <Button variant="outline" type="button" disabled={pending} onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}
