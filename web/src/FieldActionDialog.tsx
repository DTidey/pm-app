// Packet 099 (spec 065 section f): retire, restore and promote, each with a confirmation Dialog.
// CF-09: a retire or restore changes only the state, and the stored values stay. CF-14, AC-24
// rule 10: the promotion Dialog shows the server preview, and the promotion sends its revision.
// Convert and remove option come with I3-19.
import { useCallback, useEffect, useRef, useState } from "react";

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
import { fieldFailureMessage, promotionFailureMessage } from "./fieldMessages";
import {
  type FieldDefinition,
  type FieldTier,
  type PromotionPreview,
  type RecordType,
  type Send,
  promoteField,
  readPromotion,
  restoreField,
  retireField,
} from "./fieldsApi";
import { FIELD_LIMITS, RECORD_NOUNS } from "./fieldLabels";
import { OptionChip } from "./FieldOptions";

export type FieldActionKind = "retire" | "restore" | "promote";

export interface FieldAction {
  kind: FieldActionKind;
  field: FieldDefinition;
}

export interface FieldActionDialogProps {
  action: FieldAction;
  tier: FieldTier;
  send: Send;
  csrfToken: string;
  onDone: (notice: string, session: SessionHandle | null) => void;
  onClose: () => void;
  onSignedOut: OnSignedOut;
  // The control that gets the focus when the Dialog closes.
  returnFocus: (done: boolean) => HTMLElement | null;
}

const TITLES: Record<FieldActionKind, string> = {
  retire: "Retire field",
  restore: "Restore field",
  promote: "Promote to an organisation field",
};

const CONFIRM: Record<FieldActionKind, string> = {
  retire: "Retire field",
  restore: "Restore field",
  promote: "Promote field",
};

const DONE: Record<FieldActionKind, (label: string) => string> = {
  retire: (label) => `Field ${label} is retired.`,
  restore: (label) => `Field ${label} is restored.`,
  promote: (label) => `Field ${label} is now an organisation field.`,
};

// Packet 172 (CF-14): a promotion keeps the record type, so the text names it.
function description(kind: FieldActionKind, label: string, recordType: RecordType): string {
  if (kind === "retire") {
    return `${label} leaves forms, cards and filters. Its stored values stay, and you can restore it later.`;
  }
  if (kind === "restore") {
    return `${label} shows again on forms, cards and filters, with its stored values.`;
  }
  return `${label} becomes an organisation ${RECORD_NOUNS[recordType]} field. Its key and its stored values stay.`;
}

export function FieldActionDialog(props: FieldActionDialogProps) {
  const { action, onClose, returnFocus } = props;
  const flow = useActionFlow(props);
  const { kind, field } = action;
  return (
    <Dialog open onOpenChange={(next) => !next && onClose()}>
      <DialogContent showCloseButton={false} finalFocus={() => returnFocus(flow.done.current) ?? true}>
        <DialogHeader>
          <DialogTitle>{TITLES[kind]}</DialogTitle>
          <DialogDescription>{description(kind, field.label, field.record_type)}</DialogDescription>
        </DialogHeader>
        {kind === "promote" && <PromotionDetails preview={flow.preview} loading={flow.loading} />}
        {flow.alert !== "" && <p role="alert">{flow.alert}</p>}
        <DialogFooter>
          <Button variant="outline" type="button" onClick={onClose}>
            Cancel
          </Button>
          <Button type="button" disabled={flow.pending || flow.blocked} onClick={() => void flow.confirm()}>
            {CONFIRM[kind]}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function usePreview(props: FieldActionDialogProps, setAlert: (text: string) => void) {
  const { action, send, onSignedOut } = props;
  const [preview, setPreview] = useState<PromotionPreview | null>(null);
  const [loading, setLoading] = useState(action.kind === "promote");
  const load = useCallback(async () => {
    setLoading(true);
    const result = await readPromotion(send, action.field.id, "user");
    setLoading(false);
    if (result.kind === "ok") {
      setPreview(result.data);
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else {
      setPreview(null);
      setAlert(promotionFailureMessage(result, action.field.record_type));
    }
  }, [send, action.field.id, action.field.record_type, onSignedOut, setAlert]);
  useEffect(() => {
    if (action.kind === "promote") {
      void load();
    }
  }, [action.kind, load]);
  return { preview, loading, load };
}

function useActionFlow(props: FieldActionDialogProps) {
  const { action, tier, send, csrfToken, onDone, onSignedOut } = props;
  const [alert, setAlert] = useState("");
  const [pending, setPending] = useState(false);
  const done = useRef(false);
  const { preview, loading, load } = usePreview(props, setAlert);
  const blocked = action.kind === "promote" && (preview === null || preview.limit_reached);

  const call = (): Promise<ApiResult<FieldDefinition>> | null => {
    if (action.kind === "retire") {
      return retireField(send, action.field.id, csrfToken);
    }
    if (action.kind === "restore") {
      return restoreField(send, action.field.id, csrfToken);
    }
    return preview === null ? null : promoteField(send, preview, csrfToken);
  };

  const confirm = async () => {
    const request = pending || blocked ? null : call();
    if (request === null) {
      return;
    }
    setPending(true);
    setAlert("");
    const session = currentSession();
    const result = await request;
    setPending(false);
    if (result.kind === "ok") {
      done.current = true;
      onDone(DONE[action.kind](result.data.label), session);
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else {
      // A retire or a restore checks the tier of the field. A promotion checks the organisation.
      const recordType = action.field.record_type;
      setAlert(
        action.kind === "promote"
          ? promotionFailureMessage(result, recordType)
          : fieldFailureMessage(result, tier, recordType),
      );
      if (result.kind === "conflict" && result.problem === "revision_conflict" && action.kind === "promote") {
        void load();
      }
    }
  };
  return { alert, pending, blocked, preview, loading, confirm, done };
}

function PromotionDetails({ preview, loading }: { preview: PromotionPreview | null; loading: boolean }) {
  if (loading) {
    return <p role="status">Loading the preview.</p>;
  }
  if (preview === null) {
    return null;
  }
  const options = preview.field.settings.options ?? [];
  const limit = FIELD_LIMITS.organisation;
  const noun = RECORD_NOUNS[preview.field.record_type];
  return (
    <div className="promotion-preview">
      <p>{preview.statement}</p>
      <p>Label: {preview.field.label}</p>
      {options.length > 0 && (
        <ul aria-label="Options" className="promotion-options" role="list">
          {options.map((option) => (
            <li key={option.id}>
              <OptionChip label={option.label} colour={option.colour} />
            </li>
          ))}
        </ul>
      )}
      <p>
        Active organisation {noun} fields: {preview.active_organisation_fields} of {limit}.
      </p>
      {preview.limit_reached && (
        <p role="alert">The limit of {limit} active organisation {noun} fields is reached. Retire an organisation field first.</p>
      )}
    </div>
  );
}
