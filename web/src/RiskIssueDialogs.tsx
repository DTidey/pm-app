// Packet 162 (spec 147 section b, AC-11, PUB-01, AC-20, CON-01): the Dialogs of the risks/issues
// register. The owner and administrators create a risk/issue and change its kind, status and
// responsible person (a managed edit, Open and Closed projects only, LIF-03). They correct its text
// with a reason and withdraw it with a reason in every project state. Administrators restore it.
// An edit, a correction and a withdrawal send `If-Match`. After a `409 revision_conflict` the
// input stays, and the `current` record of the answer becomes the base (CON-01).
//
// Packet 172 (spec 147 section f, CF-05): the create Dialog shows the organisation risk/issue
// fields and the project custom fields on risks/issues (RecordCreateFields). An edit refused for
// an empty required field names the field.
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
import {
  type DraftErrors,
  type RiskAction,
  type RiskDraft,
  correctionBody,
  createBody,
  draftErrors,
  draftOf,
  managedBody,
  rebaseDraft,
} from "./riskDraft";
import { RecordCreateFields, type RecordCreateState, useRecordCreateFields } from "./RecordCreateFields";
import { ManagedFields, TextFields } from "./RiskIssueFields";
import {
  RISK_REASON_MAX,
  type RiskIssueView,
  createRiskIssue,
  isRiskIssueView,
  patchRiskIssue,
  restoreRiskIssue,
  withdrawRiskIssue,
} from "./riskIssuesApi";
import { UpdateTextField } from "./UpdateTextField";

const TITLES: Record<RiskAction, string> = {
  create: "New risk or issue",
  edit: "Edit risk or issue",
  correct: "Correct risk or issue",
  withdraw: "Withdraw risk or issue",
  restore: "Restore risk or issue",
};

const SUBMITS: Record<RiskAction, string> = {
  create: "Create",
  edit: "Save changes",
  correct: "Save correction",
  withdraw: "Withdraw",
  restore: "Restore",
};

const NOTES: Record<RiskAction, string> = {
  create: "The kind and the title are required. The default status is Open.",
  edit: "Change the kind, the status or the responsible person. No reason is needed.",
  correct: "A text change is a correction. Readers see an Edited marker. A reason is required.",
  withdraw: "Readers no longer see a withdrawn risk or issue. An administrator can restore it. A reason is required.",
  restore: "The risk or issue returns to the register. A reason is required.",
};

export const RISK_CONFLICT_MESSAGE =
  "Someone changed the risk or issue after you opened it. Your input is kept. Save again to replace the current version.";
export const RISK_GONE_MESSAGE = "This risk or issue is no longer available.";
export const RISK_RETRY_MESSAGE = "The server was busy, and nothing changed. Try again.";

export interface RiskDialogProps {
  action: RiskAction;
  projectId: string;
  // The record as the page shows it now. Null for a create. A newer revision after a conflict
  // becomes the base.
  record: RiskIssueView | null;
  // The page no longer shows the record, for example after a withdrawal elsewhere. The Dialog then
  // shows no text and Save is disabled (AC-20, AC-29).
  gone: boolean;
  csrfToken: string;
  onStart: () => void;
  // The write succeeded. `saved` is the answer record, null for a withdrawal.
  onDone: (action: RiskAction, saved: RiskIssueView | null, session: SessionHandle | null) => void;
  // A refusal that can mean the record changed: the register reads again. `withdrawn`: the reader
  // can no longer see the record (404 or 409 risk_issue_withdrawn, AC-29).
  onRefused: (withdrawn: boolean) => void;
  // A denial: the project page and the register read again.
  onDenied: () => void;
  onClose: () => void;
  onSignedOut: OnSignedOut;
  finalFocus: () => HTMLElement | null;
}

function describe(action: RiskAction, base: RiskIssueView | null, gone: boolean): string {
  if (gone) {
    return RISK_GONE_MESSAGE;
  }
  return base === null ? NOTES[action] : `${base.display_id}: ${base.title}. ${NOTES[action]}`;
}

export function RiskIssueDialog(props: RiskDialogProps) {
  const { action, gone, onClose, finalFocus } = props;
  const flow = useRiskFlow(props);
  return (
    <Dialog open onOpenChange={(next) => !next && !flow.pending && onClose()}>
      <DialogContent showCloseButton={false} finalFocus={() => finalFocus() ?? true}>
        <form onSubmit={(event) => { event.preventDefault(); void flow.save(); }} noValidate>
          <DialogHeader>
            <DialogTitle>{TITLES[action]}</DialogTitle>
            <DialogDescription>{describe(action, flow.base, gone)}</DialogDescription>
          </DialogHeader>
          {flow.pending && <p role="status">Saving.</p>}
          {/* Outside the fields: a refusal that drops the record keeps its own message. */}
          <FieldError id={`risk-${action}-error`} messages={flow.errors.form} />
          {!gone && <DialogFields props={props} flow={flow} />}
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

type RiskFlow = ReturnType<typeof useRiskFlow>;

function DialogFields({ props, flow }: { props: RiskDialogProps; flow: RiskFlow }) {
  const { action, projectId, onSignedOut } = props;
  const group = { idBase: `risk-${action}`, draft: flow.draft, setDraft: flow.setDraft, errors: flow.errors, readOnly: flow.pending };
  return (
    <>
      {(action === "create" || action === "edit") && (
        <ManagedFields {...group} projectId={projectId} onSignedOut={onSignedOut} />
      )}
      {(action === "create" || action === "correct") && <TextFields {...group} />}
      {action === "create" && <RecordCreateFields idPrefix="risk-create-field" state={flow.fields} disabled={flow.pending} />}
      {action !== "create" && action !== "edit" && (
        <UpdateTextField
          id={`risk-${action}-reason`}
          label="Reason"
          value={flow.draft.reason}
          max={RISK_REASON_MAX}
          errors={flow.errors.reason}
          readOnly={flow.pending}
          onChange={(reason) => flow.setDraft({ reason })}
        />
      )}
    </>
  );
}

function send(
  props: RiskDialogProps,
  base: RiskIssueView | null,
  draft: RiskDraft,
  fields: RecordCreateState,
): Promise<ApiResult<RiskIssueView | undefined>> {
  const { action, projectId, csrfToken } = props;
  if (action === "create") {
    const values = fields.values();
    return createRiskIssue(projectId, { ...createBody(draft), ...(values === undefined ? {} : { custom_values: values }) }, csrfToken);
  }
  if (base === null) {
    return Promise.resolve({ kind: "failed" }); // every other action needs its record
  }
  if (action === "edit") {
    return patchRiskIssue(base.id, base.revision, managedBody(draft, base), csrfToken);
  }
  if (action === "correct") {
    return patchRiskIssue(base.id, base.revision, correctionBody(draft, base), csrfToken);
  }
  if (action === "withdraw") {
    return withdrawRiskIssue(base.id, base.revision, draft.reason, csrfToken);
  }
  return restoreRiskIssue(base.id, draft.reason, csrfToken);
}

function useMounted() {
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  return mounted;
}

function useRiskFlow(props: RiskDialogProps) {
  const { action, record } = props;
  const fields = useRecordCreateFields(
    { recordType: "risk_issue", projectId: props.projectId },
    props.onSignedOut,
    action === "create",
  );
  // CON-01: the base is the record at the opening. Only a 409 changes it: its `current` becomes the
  // base. After a 409 whose `current` is no record, the next shown revision becomes the base.
  const [base, setBaseState] = useState(record);
  const [conflicted, setConflicted] = useState(false);
  const [draft, setDraftState] = useState<RiskDraft>(() => draftOf(record));
  const setDraft = (change: Partial<RiskDraft>) => setDraftState((before) => ({ ...before, ...change }));
  // CON-01: only the fields that differ from the old base survive a new base.
  const setBase = (next: RiskIssueView) => {
    setBaseState(next);
    setDraftState((before) => rebaseDraft(before, base, next));
  };
  if (conflicted && record !== null && base !== null && record.revision > base.revision) {
    setConflicted(false);
    setBase(record);
  }
  const [errors, setErrors] = useState<DraftErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const mounted = useMounted();

  const save = async () => {
    if (pendingRef.current || props.gone) {
      return;
    }
    const local = draftErrors(action, draft, base);
    const fieldsReady = action !== "create" || fields.check();
    if (Object.keys(local).length > 0 || !fieldsReady) {
      setErrors(local);
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    props.onStart();
    const session = currentSession();
    const result = await send(props, base, draft, fields);
    pendingRef.current = false;
    if (!mounted.current) {
      return;
    }
    setPending(false);
    applyAnswer(result, session, { props, base, fields, setErrors, setBase, setConflicted });
  };

  return { base, draft, setDraft, errors, pending, save, fields };
}

interface AnswerContext {
  props: RiskDialogProps;
  base: RiskIssueView | null;
  fields: RecordCreateState;
  setErrors: (errors: DraftErrors) => void;
  setBase: (base: RiskIssueView) => void;
  setConflicted: (conflicted: boolean) => void;
}

const CONFLICT_MESSAGES: Record<string, string> = {
  risk_issue_withdrawn: "This risk or issue is withdrawn.",
  risk_issue_not_withdrawn: "This risk or issue is not withdrawn.",
};

function applyConflict(result: { problem: string | null; current?: unknown }, context: AnswerContext) {
  const { props, setErrors } = context;
  if (result.problem === "revision_conflict" || result.problem === null) {
    if (props.record !== null && isRiskIssueView(result.current, props.record.id)) {
      context.setBase(result.current);
    } else {
      context.setConflicted(true);
    }
    setErrors({ form: [RISK_CONFLICT_MESSAGE] });
  } else {
    setErrors({ form: [CONFLICT_MESSAGES[result.problem] ?? "The change was not saved. Try again."] });
  }
  props.onRefused(props.action !== "restore" && result.problem === "risk_issue_withdrawn");
}

// The message of a refusal that needs no other step.
function refusalText(result: ApiResult<unknown>, create: boolean): string {
  if (result.kind === "invalid") {
    return "Check the fields.";
  }
  if (result.kind === "invalid-reference") {
    return "This person cannot be the responsible person. Choose another person.";
  }
  if (result.kind === "mixed-edit") {
    return "Correct the text and change the other fields in separate saves.";
  }
  if (result.kind === "failed" && result.retry === true) {
    return RISK_RETRY_MESSAGE;
  }
  return create ? "The risk or issue was not created. Try again." : "The change was not saved. Try again.";
}

// CF-05: the next ordinary edit of a risk/issue needs a value for each required field.
function requiredFirst(base: RiskIssueView | null, key: string | undefined): string {
  const label = base?.custom_values?.find((field) => field.key === key)?.label ?? "A required field";
  return `${label} needs a value first. Set it in the fields of this risk or issue, then save again.`;
}

function applyAnswer(result: ApiResult<RiskIssueView | undefined>, session: SessionHandle | null, context: AnswerContext) {
  const { props, setErrors } = context;
  const create = props.action === "create";
  if (result.kind === "ok") {
    props.onDone(props.action, result.data ?? null, session);
  } else if (result.kind === "signed-out") {
    props.onSignedOut(result.reason);
  } else if (result.kind === "conflict") {
    applyConflict(result, context);
  } else if (result.kind === "not-found") {
    setErrors({ form: [create ? "This project is no longer available." : RISK_GONE_MESSAGE] });
    if (create) {
      props.onDenied();
    } else {
      // A withdrawn record is not in the register, so a restore 404 drops nothing there.
      props.onRefused(props.action !== "restore");
    }
  } else if (result.kind === "forbidden") {
    setErrors({ form: [create ? "You cannot add a risk or issue to this project." : "You cannot change this risk or issue."] });
    props.onDenied();
  } else if (result.kind === "field-refused" && create) {
    const message = context.fields.refused(result.key, result.problem);
    setErrors(message === null ? {} : { form: [message] });
  } else if (result.kind === "field-refused" && result.problem === "field_value_not_valid") {
    setErrors({ form: [requiredFirst(context.base, result.key)] });
  } else {
    setErrors({ form: [refusalText(result, create)] });
  }
}
