// Packet 160 (spec 147 section c, PUB-01, AC-20, CON-01): the Dialogs of the written updates
// section. The owner and administrators correct and withdraw an update with a reason, in every
// project state (LIF-03). Administrators restore it and read its revisions. A correction and a
// withdrawal send `If-Match`. After a `409 revision_conflict` the input stays, and the `current`
// update of the answer becomes the base, so a second save replaces it (CON-01).
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import { type ApiResult, type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { FieldError } from "./FieldError";
import { serverTime } from "./TaskActivity";
import {
  UPDATE_BODY_MAX,
  UPDATE_REASON_MAX,
  type UpdateView,
  correctUpdate,
  isUpdateView,
  restoreUpdate,
  withdrawUpdate,
} from "./updatesApi";
import { UpdateTextField, textErrors } from "./UpdateTextField";

export type UpdateAction = "correct" | "withdraw" | "restore";

const TITLES: Record<UpdateAction, string> = {
  correct: "Correct update",
  withdraw: "Withdraw update",
  restore: "Restore update",
};

const SUBMITS: Record<UpdateAction, string> = {
  correct: "Save correction",
  withdraw: "Withdraw update",
  restore: "Restore update",
};

const NOTES: Record<UpdateAction, string> = {
  correct: "The publication time stays. Readers see an Edited marker.",
  withdraw: "Readers no longer see a withdrawn update. An administrator can restore it.",
  restore: "The update returns with its original publication time.",
};

export const UPDATE_CONFLICT_MESSAGE =
  "Someone changed the update after you opened it. Your text is kept. Save again to replace the current version.";
export const UPDATE_GONE_MESSAGE = "This update is no longer available.";

interface ActionErrors {
  form?: string[];
  body?: string[];
  reason?: string[];
}

export interface UpdateActionDialogProps {
  action: UpdateAction;
  // The update as the list shows it now. A newer revision becomes the base.
  update: UpdateView;
  // The list no longer holds the update, for example after a withdrawal elsewhere. The Dialog then
  // shows neither the body nor the typed text, and Save is disabled (AC-20, AC-29).
  gone: boolean;
  csrfToken: string;
  // The write succeeded.
  onDone: (action: UpdateAction, session: SessionHandle | null) => void;
  // A save starts: the section clears its status line.
  onStart: () => void;
  // A refusal that can mean the update changed: the lists read again. `withdrawn`: the answer says
  // that the reader can no longer see the update (404 or 409 update_withdrawn, AC-29).
  onRefused: (withdrawn: boolean) => void;
  // A denial: the project page and the lists read again.
  onDenied: () => void;
  onClose: () => void;
  onSignedOut: OnSignedOut;
  finalFocus: () => HTMLElement | null;
}

export function UpdateActionDialog(props: UpdateActionDialogProps) {
  const { action, gone, onClose, finalFocus } = props;
  const flow = useActionFlow(props);
  const prefix = `update-${action}`;
  return (
    <Dialog open onOpenChange={(next) => !next && !flow.pending && onClose()}>
      <DialogContent showCloseButton={false} finalFocus={() => finalFocus() ?? true}>
        <form onSubmit={(event) => { event.preventDefault(); void flow.save(); }} noValidate>
          <DialogHeader>
            <DialogTitle>{TITLES[action]}</DialogTitle>
            <DialogDescription>
              {gone
                ? UPDATE_GONE_MESSAGE
                : `Published ${serverTime(flow.base.progress_published_at)} by ${flow.base.author.name}. ${NOTES[action]} A reason is required.`}
            </DialogDescription>
          </DialogHeader>
          {flow.pending && <p role="status">Saving.</p>}
          {/* Outside the fields: a refusal that drops the update keeps its own message. */}
          <FieldError id={`${prefix}-error`} messages={flow.errors.form} />
          {!gone && <DialogFields action={action} prefix={prefix} flow={flow} />}
          <DialogFooter>
            <Button variant="outline" type="button" disabled={flow.pending} onClick={onClose}>
              Cancel
            </Button>
            {/* Inactive, not disabled, during the save, so the focused button keeps the focus. */}
            <Button type="submit" disabled={gone} aria-disabled={flow.pending || undefined}>
              {SUBMITS[action]}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

type ActionFlow = ReturnType<typeof useActionFlow>;

function DialogFields({ action, prefix, flow }: { action: UpdateAction; prefix: string; flow: ActionFlow }) {
  return (
    <>
      {action === "correct" && (
        <UpdateTextField
          id={`${prefix}-body`}
          label="Update text"
          value={flow.body}
          max={UPDATE_BODY_MAX}
          errors={flow.errors.body}
          readOnly={flow.pending}
          onChange={flow.setBody}
        />
      )}
      <UpdateTextField
        id={`${prefix}-reason`}
        label="Reason"
        value={flow.reason}
        max={UPDATE_REASON_MAX}
        errors={flow.errors.reason}
        readOnly={flow.pending}
        onChange={flow.setReason}
      />
    </>
  );
}

function localErrors(action: UpdateAction, body: string, reason: string): ActionErrors {
  const errors: ActionErrors = {};
  const bodyErrors = action === "correct" ? textErrors(body, UPDATE_BODY_MAX, "Enter the update text.", "update") : undefined;
  const reasonErrors = textErrors(reason, UPDATE_REASON_MAX, "Enter a reason.", "reason");
  if (bodyErrors !== undefined) {
    errors.body = bodyErrors;
  }
  if (reasonErrors !== undefined) {
    errors.reason = reasonErrors;
  }
  return errors;
}

function send(action: UpdateAction, base: UpdateView, body: string, reason: string, csrfToken: string): Promise<ApiResult<unknown>> {
  if (action === "correct") {
    return correctUpdate(base.id, base.revision, body, reason, csrfToken);
  }
  if (action === "withdraw") {
    return withdrawUpdate(base.id, base.revision, reason, csrfToken);
  }
  return restoreUpdate(base.id, reason, csrfToken);
}

function useActionFlow(props: UpdateActionDialogProps) {
  const { action, update, csrfToken } = props;
  // CON-01: the base is the update at the opening. Only a 409 changes it: its `current` becomes the
  // base. After a 409 whose `current` is no update record, the next list revision becomes the base.
  const [base, setBase] = useState(update);
  const [conflicted, setConflicted] = useState(false);
  if (conflicted && update.revision > base.revision) {
    setConflicted(false);
    setBase(update);
  }
  const [body, setBody] = useState(update.body);
  const [reason, setReason] = useState("");
  const [errors, setErrors] = useState<ActionErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const save = async () => {
    if (pendingRef.current || props.gone) {
      return;
    }
    const local = localErrors(action, body, reason);
    if (Object.keys(local).length > 0) {
      setErrors(local);
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    props.onStart();
    const session = currentSession();
    const result = await send(action, base, body, reason, csrfToken);
    pendingRef.current = false;
    if (!mounted.current) {
      return;
    }
    setPending(false);
    applyAnswer(result, session, { props, setErrors, setBase, setConflicted });
  };

  return { base, body, setBody, reason, setReason, errors, pending, save };
}

interface AnswerContext {
  props: UpdateActionDialogProps;
  setErrors: (errors: ActionErrors) => void;
  setBase: (base: UpdateView) => void;
  setConflicted: (conflicted: boolean) => void;
}

const CONFLICT_MESSAGES: Record<string, string> = {
  update_withdrawn: "This update is withdrawn.",
  update_not_withdrawn: "This update is not withdrawn.",
};

function applyAnswer(result: ApiResult<unknown>, session: SessionHandle | null, context: AnswerContext) {
  const { props, setErrors } = context;
  if (result.kind === "ok") {
    props.onDone(props.action, session);
  } else if (result.kind === "signed-out") {
    props.onSignedOut(result.reason);
  } else if (result.kind === "conflict") {
    if (result.problem === "revision_conflict" || result.problem === null) {
      if (isUpdateView(result.current, props.update.id)) {
        context.setBase(result.current);
      } else {
        context.setConflicted(true);
      }
      setErrors({ form: [UPDATE_CONFLICT_MESSAGE] });
    } else {
      setErrors({ form: [CONFLICT_MESSAGES[result.problem] ?? "The change was not saved. Try again."] });
    }
    props.onRefused(props.action !== "restore" && result.problem === "update_withdrawn");
  } else if (result.kind === "not-found") {
    setErrors({ form: ["This update is no longer available."] });
    // A restored update is not in the ordinary list, so a restore 404 drops nothing there.
    props.onRefused(props.action !== "restore");
  } else if (result.kind === "forbidden") {
    setErrors({ form: ["You cannot change this update."] });
    props.onDenied();
  } else if (result.kind === "invalid") {
    setErrors({ form: ["Check the text and the reason."] });
  } else {
    setErrors({ form: ["The change was not saved. Try again."] });
  }
}
