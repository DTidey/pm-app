// Packet 162 (spec 147 section b, DEC-10, DEC-62.11): the field groups of the risk/issue Dialogs.
// The managed fields (kind, status, responsible person) and the text fields (title, description,
// action notes). Each text shows a counter and has no `maxLength`, so a long paste is never cut.
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";

import type { OnSignedOut } from "./api";
import { FieldError } from "./FieldError";
import { textLength } from "./projectsApi";
import { ResponsiblePicker } from "./ResponsiblePicker";
import type { DraftErrors, RiskDraft } from "./riskDraft";
import {
  KIND_LABELS,
  RISK_ACTION_NOTES_MAX,
  RISK_DESCRIPTION_MAX,
  RISK_KINDS,
  RISK_STATUSES,
  RISK_STATUS_LABELS,
  RISK_TITLE_MAX,
  type RiskKind,
  type RiskStatus,
} from "./riskIssuesApi";
import { UpdateTextField } from "./UpdateTextField";

const number = new Intl.NumberFormat("en-GB");

export type SetDraft = (change: Partial<RiskDraft>) => void;

interface GroupProps {
  idBase: string;
  draft: RiskDraft;
  setDraft: SetDraft;
  errors: DraftErrors;
  readOnly: boolean;
}

interface ManagedProps extends GroupProps {
  projectId: string;
  onSignedOut: OnSignedOut;
}

// AC-11: the kind, the status and the responsible person.
export function ManagedFields({ idBase, draft, setDraft, readOnly, projectId, onSignedOut }: ManagedProps) {
  return (
    <>
      <div className="field">
        <label htmlFor={`${idBase}-kind`}>Kind</label>
        <NativeSelect
          id={`${idBase}-kind`}
          value={draft.kind}
          aria-disabled={readOnly || undefined}
          onChange={(event) => !readOnly && setDraft({ kind: event.target.value as RiskKind })}
        >
          {RISK_KINDS.map((kind) => (
            <NativeSelectOption key={kind} value={kind}>
              {KIND_LABELS[kind]}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
      <div className="field">
        <label htmlFor={`${idBase}-status`}>Status</label>
        <NativeSelect
          id={`${idBase}-status`}
          value={draft.status}
          aria-disabled={readOnly || undefined}
          onChange={(event) => !readOnly && setDraft({ status: event.target.value as RiskStatus })}
        >
          {RISK_STATUSES.map((status) => (
            <NativeSelectOption key={status} value={status}>
              {RISK_STATUS_LABELS[status]}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
      <ResponsiblePicker
        projectId={projectId}
        idBase={`${idBase}-person`}
        chosen={draft.person}
        onChange={(person) => setDraft({ person })}
        disabled={readOnly}
        onSignedOut={onSignedOut}
      />
    </>
  );
}

function TitleField({ idBase, draft, setDraft, errors, readOnly }: GroupProps) {
  const id = `${idBase}-title`;
  const count = textLength(draft.title);
  const over = count > RISK_TITLE_MAX;
  const hasErrors = errors.title !== undefined && errors.title.length > 0;
  return (
    <div className="field">
      <label htmlFor={id}>Title</label>
      <Input
        id={id}
        value={draft.title}
        readOnly={readOnly}
        onChange={(event) => setDraft({ title: event.target.value })}
        aria-invalid={hasErrors || over || undefined}
        aria-describedby={hasErrors ? `${id}-count ${id}-error` : `${id}-count`}
      />
      <p id={`${id}-count`} className={over ? "field-error" : "text-sm text-muted-foreground"}>
        {number.format(count)} of {number.format(RISK_TITLE_MAX)} characters
      </p>
      <FieldError id={`${id}-error`} messages={errors.title} />
    </div>
  );
}

// PUB-01: the text fields. A change of any of them is a correction with a reason.
export function TextFields(props: GroupProps) {
  const { idBase, draft, setDraft, errors, readOnly } = props;
  return (
    <>
      <TitleField {...props} />
      <UpdateTextField
        id={`${idBase}-description`}
        label="Description"
        value={draft.description}
        max={RISK_DESCRIPTION_MAX}
        errors={errors.description}
        readOnly={readOnly}
        onChange={(description) => setDraft({ description })}
      />
      <UpdateTextField
        id={`${idBase}-notes`}
        label="Action notes"
        value={draft.actionNotes}
        max={RISK_ACTION_NOTES_MAX}
        errors={errors.actionNotes}
        readOnly={readOnly}
        onChange={(actionNotes) => setDraft({ actionNotes })}
      />
    </>
  );
}
