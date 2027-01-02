// Packet 099: the field list of one tier with its form and its confirmation Dialogs. The admin
// screen and the project board use it. Nothing on screen changes before the server answers, and
// each write reloads the list from the server (as the packet 018 admin screens do).
import { type ReactNode, useCallback, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type Interaction, type Me, type OnSignedOut, type SessionHandle, isCurrentSession } from "./api";
import { type FieldAction, FieldActionDialog, type FieldActionKind } from "./FieldActionDialog";
import { FieldForm } from "./FieldForm";
import { RECORD_NOUNS, changeActive } from "./fieldLabels";
import { fieldFailureMessage } from "./fieldMessages";
import { type FieldDefinition, type FieldSet, type FieldTier, type RecordType, type Send, loadFieldSet } from "./fieldsApi";
import { FieldTable } from "./FieldTable";
import { useApiData } from "./useApiData";
import { useChangePoll } from "./useChangePoll";

// One form at a time. Each panel has its own number, so a completion closes only its own panel.
type Panel = { id: number } & ({ kind: "none" } | { kind: "create" } | { kind: "edit"; field: FieldDefinition });

export interface FieldManagerProps {
  tier: FieldTier;
  // Packet 172 (CF-02): the record type of the listed fields.
  recordType: RecordType;
  projectId: string | null;
  send: Send;
  me: Me;
  onSignedOut: OnSignedOut;
  // The heading that takes the focus after a confirmed action removed its row.
  heading: () => HTMLElement | null;
  // Packet 099: the card choices of a project (CF-06).
  extra?: (set: FieldSet, reload: (interaction: Interaction) => Promise<void>) => ReactNode;
  // The level of the list headings: under the screen heading (h2) or a section heading (h3).
  level?: 3 | 4;
}

// Packet 117: true while a row of the list shows a change in progress.
function anyChangeActive(set: FieldSet): boolean {
  return [...set.active, ...set.retired].some(changeActive);
}

// The task lists keep their packet 099 names. Packet 172: the other lists name the record type.
function listName(tier: FieldTier, recordType: RecordType): string {
  const base = tier === "organisation" ? "organisation" : "project";
  if (recordType === "task") {
    return `${base} fields`;
  }
  return tier === "organisation" ? `${base} ${RECORD_NOUNS[recordType]} fields` : `${base} fields on risks/issues`;
}

// The open form, the open Dialog and the notice of one field list.
function usePanels(reload: (interaction: Interaction) => Promise<void>) {
  const panels = useRef(0);
  const [panel, setPanel] = useState<Panel>({ id: 0, kind: "none" });
  const [action, setAction] = useState<FieldAction | null>(null);
  const trigger = useRef<HTMLElement | null>(null);
  const [saved, setSaved] = useState("");
  const [formPending, setFormPending] = useState(false);
  const open = (next: { kind: "create" } | { kind: "edit"; field: FieldDefinition }) => {
    setSaved("");
    setPanel({ ...next, id: ++panels.current });
  };
  const closePanel = (id: number) =>
    setPanel((current) => (current.id === id ? { id: ++panels.current, kind: "none" } : current));
  const afterWrite = (notice: string, session: SessionHandle | null) => {
    setSaved(notice);
    // Packet 051 round 3: the follow-up read only in the session of the write.
    if (isCurrentSession(session)) {
      void reload("background");
    }
  };
  const startAction = (kind: FieldActionKind, field: FieldDefinition, element: HTMLElement) => {
    setSaved("");
    trigger.current = element;
    setAction({ kind, field });
  };
  const busy = formPending || action !== null;
  return { panel, open, closePanel, action, setAction, startAction, trigger, saved, afterWrite, setFormPending, busy };
}

type Panels = ReturnType<typeof usePanels>;

export function FieldManager(props: FieldManagerProps) {
  const { tier, recordType, projectId, send, me, onSignedOut, extra, level = 3 } = props;
  const load = useCallback(
    (interaction: Interaction) => loadFieldSet(send, tier, recordType, projectId, interaction),
    [send, tier, recordType, projectId],
  );
  const { result, reload } = useApiData(load, onSignedOut);
  const panels = usePanels(reload);
  useChangePoll(result?.kind === "ok" && anyChangeActive(result.data), () => reload("background"));
  const canPromote = tier === "project" && me.role === "service_administrator";
  return (
    <>
      <div className="actions">
        {panels.panel.kind !== "create" && (
          <Button variant="outline" type="button" disabled={panels.busy} onClick={() => panels.open({ kind: "create" })}>
            Create field
          </Button>
        )}
      </div>
      <p role="status">{panels.saved}</p>
      <OpenPanels {...props} panels={panels} />
      {result === null && <p>Loading.</p>}
      {result !== null && result.kind !== "ok" && result.kind !== "signed-out" && (
        <p role="alert">The fields could not be loaded. {fieldFailureMessage(result, tier, recordType)}</p>
      )}
      {result?.kind === "ok" && (
        <FieldLists
          tier={tier}
          recordType={recordType}
          level={level}
          set={result.data}
          busy={panels.busy}
          canPromote={canPromote}
          onEdit={(field) => panels.open({ kind: "edit", field })}
          onAction={panels.startAction}
        />
      )}
      {result?.kind === "ok" && extra?.(result.data, reload)}
    </>
  );
}

// The open field form and the open confirmation Dialog.
function OpenPanels(props: FieldManagerProps & { panels: Panels }) {
  const { tier, recordType, projectId, send, me, onSignedOut, heading, panels } = props;
  const { panel, action, trigger } = panels;
  return (
    <>
      {panel.kind !== "none" && (
        <FieldForm
          key={panel.id}
          tier={tier}
          recordType={recordType}
          projectId={projectId}
          field={panel.kind === "edit" ? panel.field : undefined}
          send={send}
          csrfToken={me.csrf_token}
          onSaved={(field, session) => {
            panels.closePanel(panel.id);
            panels.afterWrite(`Field ${field.label} saved.`, session);
          }}
          onCancel={() => panels.closePanel(panel.id)}
          onSignedOut={onSignedOut}
          onPendingChange={panels.setFormPending}
        />
      )}
      {action !== null && (
        <FieldActionDialog
          action={action}
          tier={tier}
          send={send}
          csrfToken={me.csrf_token}
          onDone={(notice, session) => {
            panels.setAction(null);
            panels.afterWrite(notice, session);
          }}
          onClose={() => panels.setAction(null)}
          onSignedOut={onSignedOut}
          returnFocus={(done) => (done || !trigger.current?.isConnected ? heading() : trigger.current)}
        />
      )}
    </>
  );
}

interface FieldListsProps {
  tier: FieldTier;
  recordType: RecordType;
  level: 3 | 4;
  set: FieldSet;
  busy: boolean;
  canPromote: boolean;
  onEdit: (field: FieldDefinition) => void;
  onAction: (kind: FieldActionKind, field: FieldDefinition, trigger: HTMLElement) => void;
}

function FieldLists({ tier, recordType, level, set, busy, canPromote, onEdit, onAction }: FieldListsProps) {
  const Heading = level === 4 ? "h4" : "h3";
  // CF-06: the card choice of a project holds task fields only.
  const cardKeys = tier === "project" && recordType === "task" ? new Set(set.cardFieldKeys) : null;
  const name = listName(tier, recordType);
  const common = { cardKeys, busy, onEdit, onAction };
  return (
    <>
      <Heading>Active {name}</Heading>
      {set.active.length === 0 ? (
        <p>No active {name}.</p>
      ) : (
        <FieldTable label={`Active ${name}`} fields={set.active} canPromote={canPromote} {...common} />
      )}
      <Heading>Retired {name}</Heading>
      {set.retired.length === 0 ? (
        <p>No retired {name}.</p>
      ) : (
        <FieldTable label={`Retired ${name}`} fields={set.retired} canPromote={false} {...common} />
      )}
    </>
  );
}
