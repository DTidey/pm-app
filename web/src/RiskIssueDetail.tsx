// Packet 162 (spec 147 section b, AT-98.21): the detail of one risk/issue under the register. Every
// reader of the project opens it. It shows the `RI-` display ID, every field, the dates and the
// "Edited" marker of a correction. The owner and administrators get the write controls. The detail
// reads its record again on each live change and on Refresh (AC-29):
// - a `withdrawn` change hides the detail until an ok answer, and a failed read keeps it hidden
// - a `404` or a `403` closes the detail, so a withdrawn record never stays shown.
import { useCallback, useEffect, useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import type { ApiResult, OnSignedOut } from "./api";
import type { RiskAction } from "./riskDraft";
import type { RecordView } from "./RiskIssueRecords";
import {
  KIND_LABELS,
  RISK_STATUS_LABELS,
  type RiskIssueView,
  type RiskStatus,
  getRiskIssue,
  personText,
} from "./riskIssuesApi";
import { serverTime } from "./TaskActivity";
import type { ListSignal } from "./usePagedList";
import { type RiskFieldWrite, RiskIssueFieldValues } from "./RiskIssueFieldValues";

export const STATUS_BADGES: Record<RiskStatus, "todo" | "in_progress" | "done"> = {
  open: "todo",
  in_progress: "in_progress",
  closed: "done",
};

export interface Selection {
  record: RiskIssueView | null;
  hidden: boolean;
  problem: string;
  select: (record: RiskIssueView) => void;
  replace: (record: RiskIssueView) => void;
  close: (problem?: string) => void;
}

function useSelectionState() {
  const [record, setRecord] = useState<RiskIssueView | null>(null);
  const [hidden, setHidden] = useState(false);
  const [problem, setProblem] = useState("");
  // The newest read wins. A new choice or a close drops every answer that is still due.
  const reads = useRef(0);
  const selectedId = useRef<string | null>(null);
  const close = useCallback((text = "") => {
    reads.current += 1;
    selectedId.current = null;
    setRecord(null);
    setHidden(false);
    setProblem(text);
  }, []);
  const show = useCallback((next: RiskIssueView) => {
    reads.current += 1;
    selectedId.current = next.id;
    setRecord(next);
    setHidden(false);
    setProblem("");
  }, []);
  return { record, hidden, setHidden, problem, setProblem, reads, selectedId, close, show };
}

type SelectionState = ReturnType<typeof useSelectionState>;

// AC-29: an administrator reads a withdrawn record with `200` and `withdrawn: true`. The detail
// treats it as gone, so a withdrawn record leaves the detail of every reader. Administrators reach
// withdrawn content only through the withdrawn list.
function answerRead(state: SelectionState, result: ApiResult<RiskIssueView>, onSignedOut: OnSignedOut) {
  if (result.kind === "ok" && result.data.withdrawn) {
    state.close("This risk or issue is no longer available.");
  } else if (result.kind === "ok") {
    state.show(result.data);
  } else if (result.kind === "signed-out") {
    onSignedOut(result.reason);
  } else if (result.kind === "not-found" || result.kind === "forbidden") {
    state.close("This risk or issue is no longer available.");
  } else {
    state.setProblem("The risk or issue did not reload. Try Refresh.");
  }
}

// The open record of the register. It reads again on each new signal and on Refresh.
export function useSelection(signal: ListSignal, refreshes: number, onSignedOut: OnSignedOut): Selection {
  const state = useSelectionState();
  const lastSignal = useRef(signal);
  const onSignedOutRef = useRef(onSignedOut);
  useEffect(() => {
    onSignedOutRef.current = onSignedOut;
  });
  const stateRef = useRef(state);
  useEffect(() => {
    stateRef.current = state;
  });
  useEffect(() => {
    const fromWithdrawal = signal !== lastSignal.current && signal.withdrawn;
    lastSignal.current = signal;
    const id = stateRef.current.selectedId.current;
    if (id === null) {
      return;
    }
    if (fromWithdrawal) {
      stateRef.current.setHidden(true); // AC-29: fail closed until an ok answer
    }
    const request = ++stateRef.current.reads.current;
    void getRiskIssue(id, "background").then((result) => {
      if (request === stateRef.current.reads.current) {
        answerRead(stateRef.current, result, onSignedOutRef.current);
      }
    });
  }, [signal, refreshes]);
  return { record: state.record, hidden: state.hidden, problem: state.problem, select: state.show, replace: state.show, close: state.close };
}

export interface DetailControls {
  // The owner and administrators (the manager view).
  manage: boolean;
  // LIF-03: a create and a managed edit only on a project that is not archived.
  editable: boolean;
  admin: boolean;
  // A create opens with no record.
  open: (kind: RiskAction | RecordView, record: RiskIssueView | null, opener: HTMLElement) => void;
}

// Packet 168: no writer without a write, so this save never runs.
const NO_FIELD_WRITE: RiskFieldWrite = {
  csrfToken: "",
  onSaved: () => undefined,
  onStale: () => undefined,
  onSignedOut: () => undefined,
};

function Created({ record }: { record: RiskIssueView }) {
  return (
    <>
      <time dateTime={record.created_at}>{serverTime(record.created_at)}</time>
      {` by ${record.created_by.name}`}
    </>
  );
}

function DetailFacts({ record }: { record: RiskIssueView }) {
  return (
    <dl className="task-facts" aria-label={`Details of ${record.display_id}`}>
      <dt>ID</dt>
      <dd>{record.display_id}</dd>
      <dt>Kind</dt>
      <dd>{KIND_LABELS[record.kind] ?? record.kind}</dd>
      <dt>Status</dt>
      <dd>
        <Badge variant={STATUS_BADGES[record.status]}>{RISK_STATUS_LABELS[record.status] ?? record.status}</Badge>
      </dd>
      <dt>Responsible person</dt>
      <dd>{personText(record.responsible_person)}</dd>
      <dt>Created</dt>
      <dd>
        <Created record={record} />
      </dd>
      <dt>Updated</dt>
      <dd>
        <time dateTime={record.updated_at}>{serverTime(record.updated_at)}</time>
      </dd>
      {record.edited_at !== null && (
        <>
          <dt>Text</dt>
          <dd>
            <Badge>Edited</Badge> <time dateTime={record.edited_at}>{serverTime(record.edited_at)}</time>
          </dd>
        </>
      )}
    </dl>
  );
}

function detailActions(controls: DetailControls): [RiskAction | RecordView, string][] {
  const actions: [RiskAction | RecordView, string][] = [];
  if (controls.manage && controls.editable) {
    actions.push(["edit", "Edit"]);
  }
  if (controls.manage) {
    actions.push(["correct", "Correct text"], ["withdraw", "Withdraw"], ["history", "History"]);
  }
  if (controls.admin) {
    actions.push(["revisions", "Revisions"]);
  }
  return actions;
}

interface DetailProps {
  selection: Selection;
  controls: DetailControls;
  heading: React.RefObject<HTMLHeadingElement | null>;
  // Packet 168: the value write of the custom field section. Absent: the values show only.
  fieldWrite?: RiskFieldWrite;
}

export function RiskIssueDetail({ selection, controls, heading, fieldWrite }: DetailProps) {
  const { record, hidden, problem } = selection;
  if (record === null || hidden) {
    return problem === "" ? null : <p role="alert">{problem}</p>;
  }
  const headingId = `risk-detail-${record.id}`;
  return (
    <section className="panel grid gap-2" aria-labelledby={headingId}>
      <h4 id={headingId} ref={heading} tabIndex={-1}>{`${record.display_id}: ${record.title}`}</h4>
      {problem !== "" && <p role="alert">{problem}</p>}
      <DetailFacts record={record} />
      {/* Packet 168: the key remounts the section for another record, so an open editor and its
          draft never reach the save of the next record. */}
      <RiskIssueFieldValues
        key={record.id}
        record={record}
        writer={fieldWrite !== undefined && controls.manage && controls.editable}
        write={fieldWrite ?? NO_FIELD_WRITE}
      />
      <h5>Description</h5>
      <p className="whitespace-pre-wrap break-words">{record.description ?? "No description."}</p>
      <h5>Action notes</h5>
      <p className="whitespace-pre-wrap break-words">{record.action_notes ?? "No action notes."}</p>
      <div className="actions">
        {detailActions(controls).map(([kind, text]) => (
          <Button
            key={kind}
            variant="outline"
            type="button"
            aria-label={`${text} ${record.display_id}`}
            onClick={(event) => controls.open(kind, record, event.currentTarget)}
          >
            {text}
          </Button>
        ))}
        <Button variant="outline" type="button" onClick={() => selection.close()}>
          Close details
        </Button>
      </div>
    </section>
  );
}
