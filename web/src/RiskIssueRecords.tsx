// Packet 162 (PUB-01, AC-20, CF-12): the stored records of one risk/issue in a Dialog.
// - Revisions: administrators only. Each revision shows its kind, time, actor, reason and text,
//   oldest first.
// - History: the owner and administrators. Each entry shows neutral text of the change, newest
//   first. The entries hold no text and no reason.
// Both read 50 to a page with Load more. The server checks the role at each request. A denied
// read shows no entry.
import { type ReactNode, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import type { ApiResult, Interaction, OnSignedOut } from "./api";
import { listKey } from "./historyContract";
import { HistoryEntry } from "./ProjectHistory";
import {
  type RiskHistoryEntry,
  type RiskIssueView,
  type RiskRevisionKind,
  type RiskRevisionView,
  listRiskHistory,
  listRiskRevisions,
} from "./riskIssuesApi";
import { serverTime } from "./TaskActivity";
import type { ListPage } from "./usePagedList";

const KIND_LABELS: Record<RiskRevisionKind, string> = {
  created: "Created",
  corrected: "Corrected",
  withdrawn: "Withdrawn",
  restored: "Restored",
};

export type RecordView = "revisions" | "history";

interface Shown<T> {
  items: T[];
  cursor: string | null;
}

type Load<T> = (cursor: string | null, interaction: Interaction) => Promise<ApiResult<ListPage<T>>>;

// The pages of one Dialog. The newest request wins. A closed Dialog drops every answer.
function useDialogPages<T>(load: Load<T>, denied: string, failed: string, onSignedOut: OnSignedOut) {
  const [shown, setShown] = useState<Shown<T> | null>(null);
  const [problem, setProblem] = useState("");
  const latest = useRef(0);
  const answer = useRef((result: ApiResult<ListPage<T>>, before: Shown<T> | null) => {
    if (result.kind === "ok") {
      setShown({ items: [...(before?.items ?? []), ...result.data.items], cursor: result.data.next_cursor });
      setProblem("");
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else if (result.kind === "forbidden" || result.kind === "not-found") {
      setShown(null);
      setProblem(denied);
    } else {
      setProblem(failed);
    }
  });
  const loadRef = useRef(load);
  useEffect(() => {
    const request = ++latest.current;
    void loadRef.current(null, "user").then((result) => {
      if (request === latest.current) {
        answer.current(result, null);
      }
    });
    return () => {
      latest.current += 1;
    };
  }, []);
  const more = async () => {
    if (shown === null || shown.cursor === null) {
      return;
    }
    const request = ++latest.current;
    const result = await loadRef.current(shown.cursor, "user");
    if (request === latest.current) {
      answer.current(result, shown);
    }
  };
  return { shown, problem, more };
}

interface RecordDialogProps {
  view: RecordView;
  record: RiskIssueView;
  onClose: () => void;
  onSignedOut: OnSignedOut;
  finalFocus: () => HTMLElement | null;
}

export function RiskIssueRecordDialog(props: RecordDialogProps) {
  return props.view === "revisions" ? <RevisionsDialog {...props} /> : <HistoryDialog {...props} />;
}

function RevisionsDialog({ record, onClose, onSignedOut, finalFocus }: RecordDialogProps) {
  const pages = useDialogPages<RiskRevisionView>(
    (cursor, interaction) => listRiskRevisions(record.id, cursor, interaction),
    "You cannot read the revisions of this risk or issue.",
    "The revisions did not load. Close and try again.",
    onSignedOut,
  );
  return (
    <RecordShell title={`Revisions of ${record.display_id}`} note="Oldest first." pages={pages} label="Revisions" more="Load more revisions" onClose={onClose} finalFocus={finalFocus}>
      {(revision: RiskRevisionView) => <RevisionEntry revision={revision} />}
    </RecordShell>
  );
}

function HistoryDialog({ record, onClose, onSignedOut, finalFocus }: RecordDialogProps) {
  const pages = useDialogPages<RiskHistoryEntry>(
    (cursor, interaction) => listRiskHistory(record.id, cursor, interaction),
    "You cannot read the history of this risk or issue.",
    "The history did not load. Close and try again.",
    onSignedOut,
  );
  return (
    <RecordShell title={`History of ${record.display_id}`} note="Newest first." pages={pages} label="History entries" more="Load more history" onClose={onClose} finalFocus={finalFocus}>
      {(entry: RiskHistoryEntry) => <HistoryEntry view="risk-issue" entry={entry} />}
    </RecordShell>
  );
}

interface ShellProps<T> {
  title: string;
  note: string;
  pages: { shown: Shown<T> | null; problem: string; more: () => Promise<void> };
  label: string;
  more: string;
  onClose: () => void;
  finalFocus: () => HTMLElement | null;
  children: (item: T) => ReactNode;
}

function RecordShell<T extends { id: string }>({ title, note, pages, label, more, onClose, finalFocus, children }: ShellProps<T>) {
  const { shown, problem } = pages;
  return (
    <Dialog open onOpenChange={(next) => !next && onClose()}>
      <DialogContent showCloseButton={false} finalFocus={() => finalFocus() ?? true}>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{note}</DialogDescription>
        </DialogHeader>
        {problem !== "" && <p role="alert">{problem}</p>}
        {shown === null && problem === "" && <p>Loading.</p>}
        {shown !== null && shown.items.length === 0 && <p>No entry yet.</p>}
        {shown !== null && shown.items.length > 0 && (
          <ol aria-label={label} role="list">
            {shown.items.map((item, index) => (
              <li key={listKey(item, index)} className="mb-3">
                {children(item)}
              </li>
            ))}
          </ol>
        )}
        <DialogFooter>
          {shown !== null && shown.cursor !== null && (
            <Button variant="outline" type="button" onClick={() => void pages.more()}>
              {more}
            </Button>
          )}
          <Button type="button" onClick={onClose}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function optionalText(name: string, text: string | null) {
  return text === null ? null : <p className="whitespace-pre-wrap break-words">{`${name}: ${text}`}</p>;
}

function RevisionEntry({ revision }: { revision: RiskRevisionView }) {
  return (
    <>
      <p>
        <span className="font-semibold">{KIND_LABELS[revision.kind] ?? revision.kind}</span>{" "}
        <time dateTime={revision.occurred_at}>{serverTime(String(revision.occurred_at))}</time> by {revision.actor?.name ?? "Unknown user"}
      </p>
      {optionalText("Reason", revision.reason)}
      <p className="whitespace-pre-wrap break-words">{`Title: ${revision.title}`}</p>
      {optionalText("Description", revision.description)}
      {optionalText("Action notes", revision.action_notes)}
    </>
  );
}
