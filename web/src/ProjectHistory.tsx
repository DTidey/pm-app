// Packet 154 (spec 147 section g, DEC-62.12, AC-10 note 6): the project history section of the
// project page, for the owner and administrators only. The page shows it only with the manager
// view, and the server checks the audience at each request. A denied read (for example after an
// owner change) shows no entry. The newest entries come first, 50 to a page, with Load more.
//
// Packet 162 (spec 147 sections b and g, CF-12): the neutral text of the five `risk_issue.*`
// actions, for the history Dialog of a risk/issue. The project history route returns `project.*`
// entries only (spec 159). An entry with an unknown action, or without the fields of its action,
// shows "made a change." and never fails the list.
import { useCallback, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut } from "./api";
import { LIFECYCLE_LABELS } from "./labels";
import { RagBadge } from "./ProjectRag";
import { type ProjectHistoryEntry, type ProjectHistoryPage, getProjectHistory } from "./projectsApi";
import { KIND_LABELS, RISK_STATUS_LABELS, type RiskHistoryEntry, personText } from "./riskIssuesApi";
import { serverTime } from "./TaskActivity";

const FIELD_LABELS: Record<string, string> = {
  name: "name",
  description: "description",
  start_date: "start date",
  target_date: "target date",
  priority: "priority",
  lifecycle_status: "status",
};

interface ProjectHistoryProps {
  projectId: string;
  // Round 2: the history reads again only when the project revision changes (a save or a live
  // `detail` change) or when `refreshes` rises (Refresh). Another reload keeps the loaded pages.
  revision: number;
  refreshes: number;
  onSignedOut: OnSignedOut;
}

interface Shown {
  items: ProjectHistoryEntry[];
  cursor: string | null;
}

export function ProjectHistory({ projectId, revision, refreshes, onSignedOut }: ProjectHistoryProps) {
  const [shown, setShown] = useState<Shown | null>(null);
  const [problem, setProblem] = useState<string>("");
  const [loadingMore, setLoadingMore] = useState(false);
  // The newest request wins. An older answer, also of Load more, is dropped.
  const latest = useRef(0);
  // SES-01 item 3: the first read comes with the opening of the page, a user action. Later reads
  // follow a save, a live change or Refresh, and go out as background reads.
  const opened = useRef(false);
  const onSignedOutRef = useRef(onSignedOut);
  useEffect(() => {
    onSignedOutRef.current = onSignedOut;
  });

  const handle = useCallback((result: ApiResult<ProjectHistoryPage>, more: Shown | null) => {
    if (result.kind === "ok") {
      const items = more === null ? result.data.items : [...more.items, ...result.data.items];
      setShown({ items, cursor: result.data.next_cursor });
      setProblem("");
    } else if (result.kind === "signed-out") {
      onSignedOutRef.current(result.reason);
    } else if (result.kind === "forbidden" || result.kind === "not-found") {
      setShown(null); // AC-10 note 6: no entry stays after a denial
      setProblem("You cannot read the history of this project.");
    } else {
      setProblem("The history did not load. Try Refresh.");
    }
  }, []);

  useEffect(() => {
    const request = ++latest.current;
    const interaction = opened.current ? "background" : "user";
    opened.current = true;
    void getProjectHistory(projectId, null, interaction).then((result) => {
      if (request === latest.current) {
        handle(result, null);
      }
    });
  }, [projectId, revision, refreshes, handle]);

  const more = async () => {
    if (shown === null || shown.cursor === null || loadingMore) {
      return;
    }
    const request = ++latest.current;
    setLoadingMore(true);
    const result = await getProjectHistory(projectId, shown.cursor, "user");
    setLoadingMore(false);
    if (request === latest.current) {
      handle(result, shown);
    }
  };

  return (
    <section className="panel" aria-labelledby="project-history-heading">
      <h3 id="project-history-heading">Project history</h3>
      {problem !== "" && <p role="alert">{problem}</p>}
      {shown === null && problem === "" && <p>Loading.</p>}
      {shown !== null && shown.items.length === 0 && <p>No history yet.</p>}
      {shown !== null && shown.items.length > 0 && (
        <ol aria-label="Project history entries" role="list">
          {shown.items.map((entry) => (
            <li key={entry.id}>
              <HistoryEntry entry={entry} />
            </li>
          ))}
        </ol>
      )}
      {shown !== null && shown.cursor !== null && (
        <Button variant="outline" type="button" aria-disabled={loadingMore || undefined} onClick={() => void more()}>
          Load more history
        </Button>
      )}
    </section>
  );
}

export function HistoryEntry({ entry }: { entry: ProjectHistoryEntry | RiskHistoryEntry }) {
  return (
    <p className="break-words">
      <time dateTime={entry.occurred_at}>{serverTime(String(entry.occurred_at))}</time> {entry.actor?.name ?? "Unknown user"}{" "}
      {typeof entry.action === "string" && entry.action.startsWith("risk_issue.") ? (
        <RiskEntryText entry={entry as RiskHistoryEntry} />
      ) : (
        <EntryText entry={entry as ProjectHistoryEntry} />
      )}
    </p>
  );
}

const UNKNOWN_CHANGE = "made a change.";

function fieldList(fields: string[]): string {
  return fields.map((field) => FIELD_LABELS[field] ?? field).join(", ");
}

// Packet 162: the labels of the risk/issue fields in a history entry.
const RISK_FIELD_LABELS: Record<string, string> = {
  title: "title",
  description: "description",
  action_notes: "action notes",
  kind: "kind",
  status: "status",
  responsible_person_id: "responsible person",
};

function riskFieldList(fields: unknown): string | null {
  if (!Array.isArray(fields) || fields.length === 0) {
    return null;
  }
  return fields.map((field) => RISK_FIELD_LABELS[String(field)] ?? String(field)).join(", ");
}

// A missing value shows as "unknown", so an entry without its fields never fails the list.
function label(labels: Record<string, string>, value: unknown): string {
  return typeof value === "string" ? (labels[value] ?? value) : "unknown";
}

// The changes of a managed edit, for example "the status from Open to Closed".
function editedText(entry: Extract<RiskHistoryEntry, { action: "risk_issue.edited" }>): string | null {
  const parts: string[] = [];
  if (entry.kind != null) {
    parts.push(`the kind from ${label(KIND_LABELS, entry.kind.from_value)} to ${label(KIND_LABELS, entry.kind.to_value)}`);
  }
  if (entry.status != null) {
    parts.push(`the status from ${label(RISK_STATUS_LABELS, entry.status.from_value)} to ${label(RISK_STATUS_LABELS, entry.status.to_value)}`);
  }
  if (entry.responsible_person != null) {
    const { from_person: from, to_person: to } = entry.responsible_person;
    parts.push(`the responsible person from ${personText(from ?? null)} to ${personText(to ?? null)}`);
  }
  return parts.length === 0 ? null : `changed ${parts.join(", ")}.`;
}

// CF-12: neutral text, never text or a reason (the entries hold none).
function riskEntryText(entry: RiskHistoryEntry): string {
  switch (entry.action) {
    case "risk_issue.created":
      if (typeof entry.kind !== "string" || typeof entry.status !== "string") {
        return UNKNOWN_CHANGE;
      }
      return `created the ${label(KIND_LABELS, entry.kind).toLowerCase()} with the status ${label(RISK_STATUS_LABELS, entry.status)}.`;
    case "risk_issue.edited":
      return editedText(entry) ?? UNKNOWN_CHANGE;
    case "risk_issue.corrected": {
      const fields = riskFieldList(entry.fields);
      return fields === null ? UNKNOWN_CHANGE : `corrected the ${fields}.`;
    }
    case "risk_issue.withdrawn":
      return "withdrew the risk or issue.";
    case "risk_issue.restored":
      return "restored the risk or issue.";
    default:
      return UNKNOWN_CHANGE;
  }
}

function RiskEntryText({ entry }: { entry: RiskHistoryEntry }) {
  return <>{riskEntryText(entry)}</>;
}

function EntryText({ entry }: { entry: ProjectHistoryEntry }) {
  if (entry.action === "project.rag_changed" && typeof entry.rating === "string") {
    return (
      <>
        set the RAG rating to <RagBadge rating={entry.rating} />
        {". Reason: "}
        <span className="whitespace-pre-wrap">{entry.reason}</span>
      </>
    );
  }
  if (entry.action === "project.lifecycle_changed" && Array.isArray(entry.fields)) {
    const from = label(LIFECYCLE_LABELS, entry.from_status);
    const to = label(LIFECYCLE_LABELS, entry.to_status);
    return <>{`changed the status from ${from} to ${to} (${fieldList(entry.fields)}).`}</>;
  }
  // Packet 162: an unknown action, or an entry without its field names, never fails the list.
  const fields = (entry as { fields?: unknown }).fields;
  if ((entry.action as string) !== "project.edited" || !Array.isArray(fields)) {
    return <>{UNKNOWN_CHANGE}</>;
  }
  return <>{`edited the ${fieldList(fields as string[])}.`}</>;
}
