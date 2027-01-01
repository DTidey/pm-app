// Packet 154 (spec 147 section g, DEC-62.12, AC-10 note 6): the project history section of the
// project page, for the owner and administrators only. The page shows it only with the manager
// view, and the server checks the audience at each request. A denied read (for example after an
// owner change) shows no entry. The newest entries come first, 50 to a page, with Load more.
//
// Packet 162 (spec 147 sections b and g, CF-12): the neutral text of the five `risk_issue.*`
// actions, for the history Dialog of a risk/issue. The project history route returns `project.*`
// entries only (spec 159). The list, not the action, chooses the texts. An entry shows the text
// of its action only when it meets the API contract of that action (`historyContract.ts`). Any
// other entry shows "made a change." in the Dialog and the packet 158 text "changed the project."
// in the project history. Neither list fails.
import { type ReactNode, useCallback, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut } from "./api";
import { type Entry, PROJECT_CONTRACTS, RISK_CONTRACTS, checked, isKnown, isObject, isPerson, listKey } from "./historyContract";
import { LIFECYCLE_LABELS, type LifecycleStatus, type RagRating, VISIBILITY_LABELS, type Visibility } from "./labels";
import { RagBadge } from "./ProjectRag";
import { type ProjectHistoryEntry, type ProjectHistoryPage, getProjectHistory } from "./projectsApi";
import {
  KIND_LABELS,
  RISK_STATUS_LABELS,
  type ResponsiblePerson,
  type RiskHistoryEntry,
  type RiskKind,
  type RiskStatus,
  personText,
} from "./riskIssuesApi";
import { serverTime } from "./TaskActivity";
import { valueChangeText } from "./valueHistory";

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
          {shown.items.map((entry, index) => (
            <li key={listKey(entry, index)}>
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
  const value: unknown = entry;
  const time = isObject(value) && typeof value.occurred_at === "string" ? value.occurred_at : "";
  const actor = isObject(value) && isObject(value.actor) ? value.actor.name : undefined;
  return (
    <p className="break-words">
      <time dateTime={time}>{time === "" ? "Unknown time" : serverTime(time)}</time>{" "}
      {typeof actor === "string" && actor.trim() !== "" ? actor : "Unknown user"}{" "}
      {view === "project" ? projectText(value) : riskText(value)}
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

// A missing or unknown value inside a valid change shows as "unknown".
function changeLabel(labels: Record<string, string>, change: unknown, key: "from_value" | "to_value"): string {
  const value = isObject(change) ? change[key] : undefined;
  return isKnown(labels, value) ? labels[value] : "unknown";
}

// Packet 165: an owner of a valid owner entry. An empty name never shows the ID.
function ownerText(owner: Entry): string {
  const name = (owner.name as string).trim();
  return name === "" ? "a user" : name;
}

// A person inside a valid change: "Not set" only for an explicit null, "unknown" for a missing or
// malformed person.
function personLabel(change: Entry, key: "from_person" | "to_person"): string {
  const value = change[key];
  if (value === null) {
    return personText(null);
  }
  return isPerson(value) ? personText(value as unknown as ResponsiblePerson) : "unknown";
}

// The changes of a managed edit, for example "the status from Open to Closed". The contract has
// matched each change to its field name.
function editedText(entry: Entry): string {
  const parts: string[] = [];
  if (isObject(entry.kind)) {
    parts.push(`the kind from ${changeLabel(KIND_LABELS, entry.kind, "from_value")} to ${changeLabel(KIND_LABELS, entry.kind, "to_value")}`);
  }
  if (isObject(entry.status)) {
    const from = changeLabel(RISK_STATUS_LABELS, entry.status, "from_value");
    parts.push(`the status from ${from} to ${changeLabel(RISK_STATUS_LABELS, entry.status, "to_value")}`);
  }
  if (isObject(entry.responsible_person)) {
    const change = entry.responsible_person;
    parts.push(`the responsible person from ${personLabel(change, "from_person")} to ${personLabel(change, "to_person")}`);
  }
  return `changed ${parts.join(", ")}.`;
}

// CF-12: neutral text, never text or a reason (the entries hold none). The text of an entry that
// meets the contract of its action (`historyContract.ts`), otherwise "made a change.".
function riskText(value: unknown): string {
  const entry = checked(RISK_CONTRACTS, value);
  switch (entry?.action) {
    case "risk_issue.created": {
      const kind = KIND_LABELS[entry.kind as RiskKind].toLowerCase();
      return `created the ${kind} with the status ${RISK_STATUS_LABELS[entry.status as RiskStatus]}.`;
    }
    case "risk_issue.edited":
      return editedText(entry);
    case "risk_issue.corrected":
      return `corrected the ${(entry.fields as string[]).map((field) => RISK_FIELD_LABELS[field] ?? field).join(", ")}.`;
    case "risk_issue.withdrawn":
      return "withdrew the risk or issue.";
    case "risk_issue.restored":
      return "restored the risk or issue.";
    case "risk_issue.custom_values_changed":
      return valueChangeText(entry);
    default:
      return UNKNOWN_CHANGE;
  }
}

// Packet 158: a grant entry names the user or the team. An empty name never shows the ID.
function grantee(entry: Entry): string {
  const type = entry.grantee_type as "user" | "team";
  const name = ((entry.grantee as Entry).name as string).trim();
  return name === "" ? `a ${type}` : `the ${type} ${name}`;
}

// Packet 158 (DEC-62.12) and packet 162 (AC6): the text of an entry that meets the contract of
// its action (`historyContract.ts`). Any other entry, also one of an action that a later packet
// adds, shows "changed the project.".
function projectText(value: unknown): ReactNode {
  const entry = checked(PROJECT_CONTRACTS, value);
  switch (entry?.action) {
    case "project.rag_changed":
      return (
        <>
          set the RAG rating to <RagBadge rating={entry.rating as RagRating} />
          {". Reason: "}
          <span className="whitespace-pre-wrap">{entry.reason as string}</span>
        </>
      );
    case "project.lifecycle_changed": {
      const from = LIFECYCLE_LABELS[entry.from_status as LifecycleStatus];
      const to = LIFECYCLE_LABELS[entry.to_status as LifecycleStatus];
      return `changed the status from ${from} to ${to} (${fieldList(entry.fields as string[])}).`;
    }
    case "project.edited":
      return `edited the ${fieldList(entry.fields as string[])}.`;
    case "project.grant_added":
      return `granted access to ${grantee(entry)}.`;
    case "project.grant_removed":
      return `removed access from ${grantee(entry)}.`;
    case "project.visibility_changed":
      return `changed the visibility to ${VISIBILITY_LABELS[entry.to_visibility as Visibility]}.`;
    // Packet 165 (DEC-62.12): the owner transfer names both owners. An empty name never shows the ID.
    case "project.owner_changed":
      return `transferred the ownership from ${ownerText(entry.from_owner as Entry)} to ${ownerText(entry.to_owner as Entry)}.`;
    // Packet 166 (DEC-62.12): the archive entries.
    case "project.archived":
      return "archived the project.";
    case "project.restored":
      return "restored the project.";
    // Packet 168 (CF-12): one changed custom value.
    case "project.custom_values_changed":
      return valueChangeText(entry);
    default:
      return PROJECT_FALLBACK;
  }
}
