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
import { type ReactNode, useCallback, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut } from "./api";
import { LIFECYCLE_LABELS, RAG_LABELS, VISIBILITY_LABELS } from "./labels";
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

// Packet 162 (AC6): the checks of an entry field. A history entry comes from the server as JSON,
// so each text reads a field only after its check. A failed check gives the fallback of the list.
type Fields = Record<string, unknown>;

function isKnown<T extends string>(labels: Record<T, string>, value: unknown): value is T {
  return typeof value === "string" && Object.hasOwn(labels, value);
}

function isFieldList(value: unknown): value is string[] {
  return Array.isArray(value) && value.length > 0 && value.every((item) => typeof item === "string" && item !== "");
}

function isNonBlank(value: unknown): value is string {
  return typeof value === "string" && value.trim() !== "";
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

// A missing value inside a valid change shows as "unknown".
function label(labels: Record<string, string>, value: unknown): string {
  return isKnown(labels, value) ? labels[value] : "unknown";
}

function changeLabel(labels: Record<string, string>, change: unknown, key: "from_value" | "to_value"): string {
  return label(labels, typeof change === "object" && change !== null ? (change as Fields)[key] : undefined);
}

// A person of a valid change: "Not set" when null or missing, "unknown" when it is no person.
function personLabel(value: unknown): string {
  if (value === null || value === undefined) {
    return personText(null);
  }
  const person = value as Fields;
  if (typeof value !== "object" || typeof person.name !== "string") {
    return "unknown";
  }
  return personText({ id: String(person.id), name: person.name, active: person.active !== false });
}

// The changes of a managed edit, for example "the status from Open to Closed". Only an entry with
// a valid `fields` list shows its changes.
function editedText(entry: Fields): string | null {
  if (!isFieldList(entry.fields)) {
    return null;
  }
  const parts: string[] = [];
  if (entry.kind != null) {
    parts.push(`the kind from ${changeLabel(KIND_LABELS, entry.kind, "from_value")} to ${changeLabel(KIND_LABELS, entry.kind, "to_value")}`);
  }
  if (entry.status != null) {
    const from = changeLabel(RISK_STATUS_LABELS, entry.status, "from_value");
    parts.push(`the status from ${from} to ${changeLabel(RISK_STATUS_LABELS, entry.status, "to_value")}`);
  }
  if (entry.responsible_person != null) {
    const change = (typeof entry.responsible_person === "object" ? entry.responsible_person : {}) as Fields;
    parts.push(`the responsible person from ${personLabel(change.from_person)} to ${personLabel(change.to_person)}`);
  }
  return parts.length === 0 ? null : `changed ${parts.join(", ")}.`;
}

function createdText(entry: Fields): string | null {
  if (!isKnown(KIND_LABELS, entry.kind) || !isKnown(RISK_STATUS_LABELS, entry.status)) {
    return null;
  }
  return `created the ${KIND_LABELS[entry.kind].toLowerCase()} with the status ${RISK_STATUS_LABELS[entry.status]}.`;
}

function correctedText(entry: Fields): string | null {
  if (!isFieldList(entry.fields)) {
    return null;
  }
  return `corrected the ${entry.fields.map((field) => RISK_FIELD_LABELS[field] ?? field).join(", ")}.`;
}

// CF-12: neutral text, never text or a reason (the entries hold none). One text builder for each
// action. A null answer, or an action not in the table, gives "made a change.".
const RISK_TEXTS: Record<string, (entry: Fields) => string | null> = {
  "risk_issue.created": createdText,
  "risk_issue.edited": editedText,
  "risk_issue.corrected": correctedText,
  "risk_issue.withdrawn": () => "withdrew the risk or issue.",
  "risk_issue.restored": () => "restored the risk or issue.",
};

function riskEntryText(entry: Fields): string {
  const text = typeof entry.action === "string" && Object.hasOwn(RISK_TEXTS, entry.action) ? RISK_TEXTS[entry.action](entry) : null;
  return text ?? UNKNOWN_CHANGE;
}

function RiskEntryText({ entry }: { entry: RiskHistoryEntry }) {
  return <>{riskEntryText(entry as unknown as Fields)}</>;
}

// Packet 158: a grant entry names the user or the team. An empty name never shows the ID.
// Packet 162: an entry without a known grantee type or a grantee name gives the fallback text.
function grantText(verb: string): (entry: Fields) => string | null {
  return (entry) => {
    const type = entry.grantee_type;
    const grantee = entry.grantee as Fields | null | undefined;
    const name = typeof grantee === "object" && grantee !== null ? grantee.name : undefined;
    if ((type !== "user" && type !== "team") || typeof name !== "string") {
      return null;
    }
    return name.trim() === "" ? `${verb} a ${type}.` : `${verb} the ${type} ${name.trim()}.`;
  };
}

function ragText(entry: Fields): ReactNode {
  if (!isKnown(RAG_LABELS, entry.rating) || !isNonBlank(entry.reason)) {
    return null;
  }
  return (
    <>
      set the RAG rating to <RagBadge rating={entry.rating} />
      {". Reason: "}
      <span className="whitespace-pre-wrap">{entry.reason}</span>
    </>
  );
}

function lifecycleText(entry: Fields): string | null {
  if (!isFieldList(entry.fields) || !isKnown(LIFECYCLE_LABELS, entry.from_status) || !isKnown(LIFECYCLE_LABELS, entry.to_status)) {
    return null;
  }
  const from = LIFECYCLE_LABELS[entry.from_status];
  return `changed the status from ${from} to ${LIFECYCLE_LABELS[entry.to_status]} (${fieldList(entry.fields)}).`;
}

function editedProjectText(entry: Fields): string | null {
  return isFieldList(entry.fields) ? `edited the ${fieldList(entry.fields)}.` : null;
}

function visibilityText(entry: Fields): string | null {
  return isKnown(VISIBILITY_LABELS, entry.to_visibility) ? `changed the visibility to ${VISIBILITY_LABELS[entry.to_visibility]}.` : null;
}

// Packet 158 (DEC-62.12) and packet 162 (AC6): one text builder for each project action. Each
// builder checks the fields of its action first.
const PROJECT_TEXTS: Record<string, (entry: Fields) => ReactNode> = {
  "project.rag_changed": ragText,
  "project.lifecycle_changed": lifecycleText,
  "project.edited": editedProjectText,
  "project.grant_added": grantText("granted access to"),
  "project.grant_removed": grantText("removed access from"),
  "project.visibility_changed": visibilityText,
};

function EntryText({ entry }: { entry: ProjectHistoryEntry }) {
  const fields = entry as unknown as Fields;
  const action = fields.action;
  const text = typeof action === "string" && Object.hasOwn(PROJECT_TEXTS, action) ? PROJECT_TEXTS[action](fields) : null;
  // Packet 158: an action that this page does not know, for example one of a later packet, shows
  // a neutral text. Packet 162: the one fallback of the project history, also for an invalid entry.
  return <>{text ?? PROJECT_FALLBACK}</>;
}
