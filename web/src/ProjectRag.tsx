// Packet 154 (spec 147 section g, PR-02, PR-05, AC-10): the RAG section of the project page.
// Every reader of the project reads the current rating, its reason, the date and who set it
// (AC-10 note 6, AT-91). The rating shows as a Badge with its text, and the colour is a second
// signal, never the only one (PR-05, WCAG 1.4.1). The owner and administrators change it in a
// Dialog with a required reason (AC-10 notes 2 to 4). An archived project offers no change
// (DEC-27). The reason box has no `maxLength`, so a long paste is never cut (section 12.1).
import { useEffect, useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

import { type ApiResult, type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { FieldError, describedBy } from "./FieldError";
import { RAG_LABELS, type RagRating } from "./labels";
import {
  type ProjectDetail,
  RAG_REASON_MAX,
  type RagView,
  isProjectDetail,
  setProjectRag,
  textLength,
} from "./projectsApi";
import { serverTime } from "./TaskActivity";

// The select option palette of packet 099 gives each rating a colour with 4.5:1 text contrast.
const RAG_VARIANTS = {
  red: "option-red",
  amber: "option-orange",
  green: "option-green",
  not_rated: "team",
} as const;

const number = new Intl.NumberFormat("en-GB");

export const RAG_CONFLICT_MESSAGE =
  "The project changed while you were rating it. The current rating is shown. Your rating and reason are kept. " +
  "Save again to replace the current rating.";
export const RAG_UNCHANGED_MESSAGE = "The project is already Not rated. Choose a colour.";

// PR-05: the rating text with the colour as a second signal.
export function RagBadge({ rating }: { rating: RagRating }) {
  return (
    <Badge variant={RAG_VARIANTS[rating]}>
      <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />
      {RAG_LABELS[rating]}
    </Badge>
  );
}

interface RagSectionProps {
  project: ProjectDetail;
  csrfToken: string;
  onSaved: (saved: ProjectDetail | null, session: SessionHandle | null) => void;
  // A refusal that can mean the project changed: the page reads it again.
  onStale: () => void;
  onSignedOut: OnSignedOut;
}

export function RagSection({ project, csrfToken, onSaved, onStale, onSignedOut }: RagSectionProps) {
  const [open, setOpen] = useState(false);
  const changeButton = useRef<HTMLButtonElement>(null);
  // AC-10, DEC-27: the manager view holds `revision`, and an archived project is read-only.
  const changeable = project.revision !== undefined && !project.archived;
  if (open && !changeable) {
    setOpen(false);
  }
  return (
    <section className="panel" aria-labelledby="project-rag-heading">
      <h3 id="project-rag-heading">RAG rating</h3>
      <RagFacts rag={project.rag} />
      {changeable && (
        <div className="actions">
          <Button type="button" ref={changeButton} onClick={() => setOpen(true)}>
            Change rating
          </Button>
        </div>
      )}
      {open && changeable && (
        <RagDialog
          project={project}
          csrfToken={csrfToken}
          onSaved={(saved, session) => {
            setOpen(false);
            onSaved(saved, session);
          }}
          onStale={onStale}
          onClose={() => setOpen(false)}
          onSignedOut={onSignedOut}
          returnFocus={() => changeButton.current}
        />
      )}
    </section>
  );
}

// AC-10 note 6: the current entry only. A project that was never rated shows no reason.
function RagFacts({ rag }: { rag: RagView }) {
  return (
    <dl className="task-facts" aria-label="Current RAG rating">
      <dt>Rating</dt>
      <dd>
        <RagBadge rating={rag.rating} />
      </dd>
      {rag.reason !== null && (
        <>
          <dt>Reason</dt>
          <dd className="whitespace-pre-wrap break-words">{rag.reason}</dd>
        </>
      )}
      {rag.set_at !== null && (
        <>
          <dt>Set</dt>
          <dd>
            <time dateTime={rag.set_at}>{serverTime(rag.set_at)}</time>
            {rag.set_by !== null && ` by ${rag.set_by.name}`}
          </dd>
        </>
      )}
    </dl>
  );
}

interface RagDialogProps {
  project: ProjectDetail;
  csrfToken: string;
  onSaved: (saved: ProjectDetail | null, session: SessionHandle | null) => void;
  onStale: () => void;
  onClose: () => void;
  onSignedOut: OnSignedOut;
  returnFocus: () => HTMLElement | null;
}

interface RagErrors {
  form?: string[];
  rating?: string[];
  reason?: string[];
}

function localErrors(reason: string): RagErrors {
  if (reason.trim() === "") {
    return { reason: ["Enter a reason."] };
  }
  const over = textLength(reason) - RAG_REASON_MAX;
  if (over > 0) {
    return { reason: [`The reason is too long. Remove ${number.format(over)} ${over === 1 ? "character" : "characters"}.`] };
  }
  return {};
}

function RagDialog(props: RagDialogProps) {
  const { project, onClose, returnFocus } = props;
  const flow = useRagFlow(props);
  const count = textLength(flow.reason);
  const reasonInvalid = describedBy("project-rag-reason-error", flow.errors.reason);
  return (
    <Dialog open onOpenChange={(next) => !next && !flow.pending && onClose()}>
      <DialogContent showCloseButton={false} finalFocus={() => returnFocus() ?? true}>
        <form onSubmit={(event) => { event.preventDefault(); void flow.save(); }} noValidate>
          <DialogHeader>
            <DialogTitle>Change RAG rating</DialogTitle>
            <DialogDescription>
              {`${project.name}. The current rating is ${RAG_LABELS[flow.base.rag.rating]}. A reason is required.`}
            </DialogDescription>
          </DialogHeader>
          {flow.pending && <p role="status">Saving.</p>}
          <FieldError id="project-rag-error" messages={flow.errors.form} />
          <div className="field">
            <label htmlFor="project-rag-rating">Rating</label>
            <NativeSelect
              id="project-rag-rating"
              value={flow.rating}
              disabled={flow.pending}
              onChange={(event) => flow.setRating(event.target.value as RagRating)}
              {...describedBy("project-rag-rating-error", flow.errors.rating)}
            >
              {(Object.keys(RAG_LABELS) as RagRating[]).map((key) => (
                <option key={key} value={key}>
                  {RAG_LABELS[key]}
                </option>
              ))}
            </NativeSelect>
            <FieldError id="project-rag-rating-error" messages={flow.errors.rating} />
          </div>
          <div className="field">
            <label htmlFor="project-rag-reason">Reason</label>
            <Textarea
              id="project-rag-reason"
              value={flow.reason}
              readOnly={flow.pending}
              onChange={(event) => flow.setReason(event.target.value)}
              aria-invalid={reasonInvalid["aria-invalid"] ?? (count > RAG_REASON_MAX || undefined)}
              aria-describedby={["project-rag-reason-count", reasonInvalid["aria-describedby"]].filter(Boolean).join(" ")}
            />
            <p id="project-rag-reason-count" className={count > RAG_REASON_MAX ? "field-error" : "text-sm text-muted-foreground"}>
              {number.format(count)} of {number.format(RAG_REASON_MAX)} characters
            </p>
            <FieldError id="project-rag-reason-error" messages={flow.errors.reason} />
          </div>
          <DialogFooter>
            <Button variant="outline" type="button" disabled={flow.pending} onClick={onClose}>
              Cancel
            </Button>
            {/* Inactive, not disabled, during the save, so the focused button keeps the focus. */}
            <Button type="submit" aria-disabled={flow.pending || undefined}>
              Save rating
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

// The draft, the base revision and the answers of a save. After a 409 the draft stays, and the
// current project becomes the base, so Save again uses its revision (CON-01).
function useRagFlow({ project, csrfToken, onSaved, onStale, onSignedOut }: RagDialogProps) {
  const [base, setBase] = useState(project);
  const [rating, setRating] = useState<RagRating>(project.rag.rating === "not_rated" ? "green" : project.rag.rating);
  const [reason, setReason] = useState("");
  const [errors, setErrors] = useState<RagErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  // A 409 whose `current` is no project record waits for a page reread with another revision as
  // its base (round 2: by revision, so a reread of the same revision is no new base).
  const [awaitingBase, setAwaitingBase] = useState<ProjectDetail | null>(null);
  if (awaitingBase !== null && project.revision !== awaitingBase.revision) {
    setAwaitingBase(null);
    setBase(project);
  }

  const apply = (result: ApiResult<ProjectDetail>, session: SessionHandle | null) =>
    applyAnswer(result, session, { project, onSaved, onStale, onSignedOut, setErrors, setBase, setAwaitingBase });

  const save = async () => {
    if (pendingRef.current) {
      return;
    }
    const local = localErrors(reason);
    if (Object.keys(local).length > 0) {
      setErrors(local);
      return;
    }
    if (rating === "not_rated" && base.rag.rating === "not_rated") {
      setErrors({ rating: [RAG_UNCHANGED_MESSAGE] });
      return;
    }
    if (base.revision === undefined) {
      setErrors({ form: ["You cannot change this rating."] });
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    const session = currentSession();
    const result = await setProjectRag(project.id, base.revision, { rating, reason }, csrfToken);
    pendingRef.current = false;
    if (!mounted.current) {
      return;
    }
    setPending(false);
    apply(result, session);
  };

  return { base, rating, setRating, reason, setReason, errors, pending, save };
}

interface AnswerContext {
  project: ProjectDetail;
  onSaved: (saved: ProjectDetail | null, session: SessionHandle | null) => void;
  onStale: () => void;
  onSignedOut: OnSignedOut;
  setErrors: (errors: RagErrors) => void;
  setBase: (base: ProjectDetail) => void;
  setAwaitingBase: (project: ProjectDetail) => void;
}

// The answer of a save. The page reads again after a refusal that can mean the project changed.
function applyAnswer(result: ApiResult<ProjectDetail>, session: SessionHandle | null, context: AnswerContext) {
  const { project, onSaved, onStale, setErrors } = context;
  if (result.kind === "ok") {
    onSaved(isProjectDetail(result.data, project.id) ? result.data : null, session);
  } else if (result.kind === "signed-out") {
    context.onSignedOut(result.reason);
  } else if (result.kind === "rag-unchanged") {
    setErrors({ rating: [RAG_UNCHANGED_MESSAGE] });
  } else if (result.kind === "invalid") {
    setErrors({ form: ["Check the rating and the reason."] });
  } else if (result.kind === "conflict") {
    if (isProjectDetail(result.current, project.id)) {
      context.setBase(result.current);
    } else {
      context.setAwaitingBase(project);
    }
    setErrors({ form: [RAG_CONFLICT_MESSAGE] });
    onStale();
  } else if (result.kind === "forbidden" || result.kind === "not-found") {
    const denied = result.kind === "forbidden" ? "You cannot change this rating." : "This project is no longer available.";
    setErrors({ form: [denied] });
    onStale();
  } else {
    setErrors({ form: ["The save failed. Try again."] });
  }
}
