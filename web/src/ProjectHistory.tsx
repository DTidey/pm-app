// Packet 154 (spec 147 section g, DEC-62.12, AC-10 note 6): the project history section of the
// project page, for the owner and administrators only. The page shows it only with the manager
// view, and the server checks the audience at each request. A denied read (for example after an
// owner change) shows no entry. The newest entries come first, 50 to a page, with Load more.
//
// Packet 162 (spec 147 sections b and g, CF-12): the neutral text of the five `risk_issue.*`
// actions, for the history Dialog of a risk/issue. The project history route returns `project.*`
// entries only (spec 159). The list, not the action, chooses the texts. In the Dialog, an entry
// with an unknown action, without an action or without the fields of its action shows "made a
// change.". In the project history, such an entry shows the packet 158 text "changed the
// project.". Neither list fails.
import { useCallback, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut } from "./api";
import { LIFECYCLE_LABELS, VISIBILITY_LABELS } from "./labels";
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
              <HistoryEntry view="project" entry={entry} />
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

// Packet 162: the list decides the text, never the action. The project history shows only the
// project texts and falls back to "changed the project.". The history Dialog of a risk/issue shows
// only the risk/issue texts and falls back to "made a change.".
export type HistoryView = "project" | "risk-issue";

interface HistoryEntryProps {
  view: HistoryView;
  entry: ProjectHistoryEntry | RiskHistoryEntry;
}

export function HistoryEntry({ view, entry }: HistoryEntryProps) {
  return (
    <p className="break-words">
      <time dateTime={entry.occurred_at}>{serverTime(String(entry.occurred_at))}</time> {entry.actor?.name ?? "Unknown user"}{" "}
      {view === "project" ? (
        <EntryText entry={entry as ProjectHistoryEntry} />
      ) : (
        <RiskEntryText entry={entry as RiskHistoryEntry} />
      )}
    </p>
  );
}

const PROJECT_FALLBACK = "changed the project.";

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

// Packet 158: a grant entry names the user or the team. An empty name never shows the ID.
// Packet 162: an entry without its grantee name gives null, so the list shows the fallback text.
function granteeText(entry: { grantee_type: "user" | "team"; grantee: { name: string } }): string | null {
  const name = (entry.grantee as { name?: unknown } | null | undefined)?.name;
  if (typeof name !== "string") {
    return null;
  }
  if (name.trim() === "") {
    return entry.grantee_type === "team" ? "a team" : "a user";
  }
  return `the ${entry.grantee_type === "team" ? "team" : "user"} ${name.trim()}`;
}

function grantText(verb: string, entry: Parameters<typeof granteeText>[0]): string | null {
  const grantee = granteeText(entry);
  return grantee === null ? null : `${verb} ${grantee}.`;
}

function EntryText({ entry }: { entry: ProjectHistoryEntry }) {
  // Packet 162: an entry without the fields of its action falls to the neutral default text, so
  // it never fails the list.
  const fields = (entry as { fields?: unknown }).fields;
  switch (entry.action) {
    case "project.rag_changed":
      if (typeof entry.rating !== "string") {
        break;
      }
      return (
        <>
          set the RAG rating to <RagBadge rating={entry.rating} />
          {". Reason: "}
          <span className="whitespace-pre-wrap">{entry.reason}</span>
        </>
      );
    case "project.lifecycle_changed": {
      if (!Array.isArray(fields)) {
        break;
      }
      const from = label(LIFECYCLE_LABELS, entry.from_status);
      const to = label(LIFECYCLE_LABELS, entry.to_status);
      return <>{`changed the status from ${from} to ${to} (${fieldList(fields as string[])}).`}</>;
    }
    case "project.edited":
      if (!Array.isArray(fields)) {
        break;
      }
      return <>{`edited the ${fieldList(fields as string[])}.`}</>;
    // Packet 158 (DEC-62.12): the grant and visibility entries, with a short neutral text.
    case "project.grant_added": {
      const text = grantText("granted access to", entry);
      if (text === null) {
        break;
      }
      return <>{text}</>;
    }
    case "project.grant_removed": {
      const text = grantText("removed access from", entry);
      if (text === null) {
        break;
      }
      return <>{text}</>;
    }
    case "project.visibility_changed":
      return <>{`changed the visibility to ${VISIBILITY_LABELS[entry.to_visibility] ?? "another value"}.`}</>;
    default:
      break;
  }
  // Packet 158: an action that this page does not know, for example one of a later packet.
  // A neutral text, and no field of the entry is read. Packet 162: the one fallback of the
  // project history, also for an incomplete entry.
  return <>{PROJECT_FALLBACK}</>;
}
