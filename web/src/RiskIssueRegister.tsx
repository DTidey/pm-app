// Packet 162 (spec 147 section b, I4-08): the risks and issues register of the project page.
// - Every reader reads the unresolved risk and issue counts and the register: the non-withdrawn
//   risks/issues with their `RI-` ID, kind, title, status, responsible person and update time,
//   newest first, with the kind and status filters of the API (DEC-10, AC-02, AC-04).
// - The owner and administrators create a risk/issue and change its kind, status and responsible
//   person on a project that is not archived (AC-11, LIF-03). They correct and withdraw in every
//   project state (PUB-01) and read the history of a record (CF-12).
// - Administrators also read the withdrawn records, restore them and read the revisions (AC-20).
// A risk/issue is never a card (DEC-10): the register is on the project page only. The page knows
// the owner and administrators by the manager view. The server checks every request again.
import { useCallback, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";

import { type Interaction, type Me, type OnSignedOut, type SessionHandle, isCurrentSession } from "./api";
import type { ProjectDetail } from "./projectsApi";
import type { RiskAction } from "./riskDraft";
import { type DetailControls, RiskIssueDetail, useSelection } from "./RiskIssueDetail";
import { RiskIssueDialog } from "./RiskIssueDialogs";
import { type RecordView, RiskIssueRecordDialog } from "./RiskIssueRecords";
import { RegisterTable, WithdrawnRegister } from "./RiskIssueTables";
import {
  type KindFilter,
  type RegisterFilters,
  type RiskIssueView,
  type StatusFilter,
  listRiskIssues,
} from "./riskIssuesApi";
import { type ListSignal, usePagedList } from "./usePagedList";

const DONE_NOTICES: Record<RiskAction, string> = {
  create: "created.",
  edit: "saved.",
  correct: "corrected.",
  withdraw: "withdrawn.",
  restore: "restored.",
};

const KIND_FILTERS: [KindFilter, string][] = [
  ["all", "Risks and issues"],
  ["risk", "Risks"],
  ["issue", "Issues"],
];

const STATUS_FILTERS: [StatusFilter, string][] = [
  ["unresolved", "Unresolved (Open and In progress)"],
  ["open", "Open"],
  ["in_progress", "In progress"],
  ["closed", "Closed"],
  ["all", "All statuses"],
];

interface RegisterProps {
  project: ProjectDetail;
  me: Me;
  signal: ListSignal;
  refreshes: number;
  // A write changed the register: the project page reads the counts again.
  onChanged: () => void;
  // A denial: the project page reads again, so the controls follow the current authority.
  onDenied: () => void;
  onSignedOut: OnSignedOut;
}

type Opened = { kind: RiskAction | RecordView; record: RiskIssueView | null };

function useRegisterLists(props: RegisterProps, filters: RegisterFilters, withdrawnOpen: boolean) {
  const { project, me, signal, refreshes, onSignedOut } = props;
  const admin = me.role === "service_administrator";
  const projectId = project.id;
  const loadRegister = useCallback(
    (cursor: string | null, interaction: Interaction) => listRiskIssues(projectId, filters, cursor, interaction),
    [projectId, filters],
  );
  const loadWithdrawn = useCallback(
    (cursor: string | null, interaction: Interaction) => listRiskIssues(projectId, null, cursor, interaction),
    [projectId],
  );
  const common = { signal, refreshes, onSignedOut, noun: "risks and issues" };
  const register = usePagedList({ ...common, load: loadRegister, active: true });
  const withdrawn = usePagedList({ ...common, load: loadWithdrawn, active: admin && withdrawnOpen });
  return { admin, register, withdrawn };
}

// The lists, the open record, the status line, the open Dialog and the focus targets.
function useRegisterSection(props: RegisterProps) {
  const { project, signal, refreshes, onSignedOut } = props;
  const [filters, setFilters] = useState<RegisterFilters>({ kind: "all", status: "unresolved" });
  const [withdrawnOpen, setWithdrawnOpen] = useState(false);
  const { admin, register, withdrawn } = useRegisterLists(props, filters, withdrawnOpen);
  const selection = useSelection(signal, refreshes, onSignedOut);
  const [notice, setNotice] = useState("");
  const [opened, setOpened] = useState<Opened | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const detailHeading = useRef<HTMLHeadingElement>(null);
  // The focus returns to the button that opened the Dialog. A withdrawal or a restoration moves the
  // record out of its list, so the focus then goes to the section heading.
  const focusTarget = useRef<HTMLElement | null>(null);
  // AC-29: a known withdrawal drops the record at once. The reread then fails closed.
  const readAll = (withdrawnId?: string) => {
    if (withdrawnId !== undefined) {
      register.drop(withdrawnId);
      if (selection.record?.id === withdrawnId) {
        selection.close();
      }
    }
    register.read(withdrawnId !== undefined);
    withdrawn.read();
  };
  const open = (kind: Opened["kind"], record: RiskIssueView | null, opener: HTMLElement) => {
    setNotice("");
    focusTarget.current = opener;
    setOpened({ kind, record });
  };
  const manage = project.revision !== undefined;
  const controls: DetailControls = { manage, editable: manage && !project.archived, admin, open };
  const lists = { register, withdrawn, withdrawnOpen, setWithdrawnOpen, filters, setFilters };
  return { lists, selection, notice, setNotice, opened, setOpened, heading, detailHeading, focusTarget, readAll, controls };
}

export type RegisterSection = ReturnType<typeof useRegisterSection>;

// After a write: the status line, and a reread only in the session of the write (packet 051 round
// 3). An own withdrawal drops the record even when the session changed.
function afterWrite(section: RegisterSection, props: RegisterProps, text: string, session: SessionHandle | null, withdrawnId?: string) {
  section.setNotice(text);
  if (isCurrentSession(session)) {
    section.readAll(withdrawnId);
    props.onChanged();
  } else if (withdrawnId !== undefined) {
    section.lists.register.drop(withdrawnId);
    section.selection.close();
  }
}

function Counts({ project }: { project: ProjectDetail }) {
  return (
    <dl className="task-facts" aria-label="Unresolved risks and issues">
      <dt>Unresolved risks</dt>
      <dd className="tabular-nums">{project.risk_count}</dd>
      <dt>Unresolved issues</dt>
      <dd className="tabular-nums">{project.issue_count}</dd>
    </dl>
  );
}

function Filters({ filters, setFilters }: { filters: RegisterFilters; setFilters: (filters: RegisterFilters) => void }) {
  return (
    <div className="actions" role="group" aria-label="Register filters">
      <div className="field">
        <label htmlFor="risk-filter-kind">Filter by kind</label>
        <NativeSelect id="risk-filter-kind" value={filters.kind} onChange={(event) => setFilters({ ...filters, kind: event.target.value as KindFilter })}>
          {KIND_FILTERS.map(([value, text]) => (
            <NativeSelectOption key={value} value={value}>
              {text}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
      <div className="field">
        <label htmlFor="risk-filter-status">Filter by status</label>
        <NativeSelect id="risk-filter-status" value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value as StatusFilter })}>
          {STATUS_FILTERS.map(([value, text]) => (
            <NativeSelectOption key={value} value={value}>
              {text}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      </div>
    </div>
  );
}

export function RiskIssueRegister(props: RegisterProps) {
  const { project } = props;
  const section = useRegisterSection(props);
  const { lists, controls, selection } = section;
  return (
    <section className="panel" aria-labelledby="project-risks-heading">
      <h3 id="project-risks-heading" ref={section.heading} tabIndex={-1}>
        Risks and issues
      </h3>
      <Counts project={project} />
      {controls.editable && (
        <div className="actions">
          <Button type="button" onClick={(event) => controls.open("create", null, event.currentTarget)}>
            New risk or issue
          </Button>
        </div>
      )}
      <Filters filters={lists.filters} setFilters={lists.setFilters} />
      <p role="status">{section.notice}</p>
      <RegisterTable
        list={lists.register}
        onOpen={(record) => {
          selection.select(record);
          requestAnimationFrame(() => section.detailHeading.current?.focus());
        }}
      />
      <RiskIssueDetail
        selection={selection}
        controls={controls}
        heading={section.detailHeading}
        fieldWrite={{
          csrfToken: props.me.csrf_token,
          onSaved: (record) => {
            selection.replace(record);
            section.setNotice(`${record.display_id} saved.`);
            props.onChanged();
          },
          onStale: () => section.readAll(),
          onSignedOut: props.onSignedOut,
        }}
      />
      {controls.admin && (
        <WithdrawnRegister open={lists.withdrawnOpen} setOpen={lists.setWithdrawnOpen} list={lists.withdrawn} controls={controls} />
      )}
      <RegisterDialogHost section={section} props={props} />
    </section>
  );
}

// The record of an open Dialog as the page shows it now, or as it was at the opening.
function current(section: RegisterSection, record: RiskIssueView): RiskIssueView {
  if (section.selection.record?.id === record.id) {
    return section.selection.record;
  }
  return section.lists.withdrawn.shown?.items.find((item) => item.id === record.id) ?? record;
}

function RegisterDialogHost({ section, props }: { section: RegisterSection; props: RegisterProps }) {
  const { opened, focusTarget, heading, selection } = section;
  if (opened === null) {
    return null;
  }
  const close = () => section.setOpened(null);
  const finalFocus = () => (focusTarget.current?.isConnected ? focusTarget.current : heading.current);
  const { kind, record } = opened;
  if ((kind === "revisions" || kind === "history") && record !== null) {
    return <RiskIssueRecordDialog view={kind} record={record} onClose={close} onSignedOut={props.onSignedOut} finalFocus={finalFocus} />;
  }
  if (kind === "revisions" || kind === "history") {
    return null;
  }
  // AC-29: an edit, a correction or a withdrawal of a record that the detail no longer shows.
  const gone = record !== null && kind !== "restore" && (selection.record?.id !== record.id || selection.hidden);
  return (
    <RiskIssueDialog
      key={`${kind}-${record?.id ?? "new"}`}
      action={kind}
      projectId={props.project.id}
      record={record === null ? null : current(section, record)}
      gone={gone}
      csrfToken={props.me.csrf_token}
      onStart={() => section.setNotice("")}
      onDone={(action, saved, session) => onDone(section, props, { action, saved, record, session })}
      onRefused={(withdrawn) => section.readAll(withdrawn && record !== null ? record.id : undefined)}
      onDenied={() => {
        section.readAll();
        props.onDenied();
      }}
      onClose={close}
      onSignedOut={props.onSignedOut}
      finalFocus={finalFocus}
    />
  );
}

interface Done {
  action: RiskAction;
  saved: RiskIssueView | null;
  record: RiskIssueView | null;
  session: SessionHandle | null;
}

function onDone(section: RegisterSection, props: RegisterProps, { action, saved, record, session }: Done) {
  const name = saved?.display_id ?? record?.display_id ?? "The risk or issue";
  if (action === "withdraw" || action === "restore") {
    section.focusTarget.current = section.heading.current;
  }
  if (saved !== null && (action === "edit" || action === "correct") && section.selection.record?.id === saved.id) {
    section.selection.replace(saved);
  }
  section.setOpened(null);
  afterWrite(section, props, `${name} ${DONE_NOTICES[action]}`, session, action === "withdraw" ? record?.id : undefined);
}
