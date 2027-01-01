// Packet 154 (spec 147 section g, DEC-62.12, AC-10 note 6): the project history section of the
// project page, for the owner and administrators only. The page shows it only with the manager
// view, and the server checks the audience at each request. A denied read (for example after an
// owner change) shows no entry. The newest entries come first, 50 to a page, with Load more.
import { useCallback, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut } from "./api";
import { LIFECYCLE_LABELS, VISIBILITY_LABELS } from "./labels";
import { RagBadge } from "./ProjectRag";
import { type ProjectHistoryEntry, type ProjectHistoryPage, getProjectHistory } from "./projectsApi";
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

function HistoryEntry({ entry }: { entry: ProjectHistoryEntry }) {
  return (
    <p className="break-words">
      <time dateTime={entry.occurred_at}>{serverTime(entry.occurred_at)}</time> {entry.actor.name}{" "}
      <EntryText entry={entry} />
    </p>
  );
}

function fieldList(fields: string[]): string {
  return fields.map((field) => FIELD_LABELS[field] ?? field).join(", ");
}

// Packet 158: a grant entry names the user or the team. An empty name never shows the ID.
function granteeText(entry: { grantee_type: "user" | "team"; grantee: { name: string } }): string {
  const name = entry.grantee.name.trim();
  if (name === "") {
    return entry.grantee_type === "team" ? "a team" : "a user";
  }
  return `the ${entry.grantee_type === "team" ? "team" : "user"} ${name}`;
}

function personText(person: { name: string }): string {
  const name = person.name.trim();
  return name === "" ? "a user" : name;
}

function EntryText({ entry }: { entry: ProjectHistoryEntry }) {
  switch (entry.action) {
    case "project.rag_changed":
      return (
        <>
          set the RAG rating to <RagBadge rating={entry.rating} />
          {". Reason: "}
          <span className="whitespace-pre-wrap">{entry.reason}</span>
        </>
      );
    case "project.lifecycle_changed": {
      const from = LIFECYCLE_LABELS[entry.from_status];
      const to = LIFECYCLE_LABELS[entry.to_status];
      return <>{`changed the status from ${from} to ${to} (${fieldList(entry.fields)}).`}</>;
    }
    case "project.edited":
      return <>{`edited the ${fieldList(entry.fields)}.`}</>;
    // Packet 158 (DEC-62.12): the grant and visibility entries, with a short neutral text.
    case "project.grant_added":
      return <>{`granted access to ${granteeText(entry)}.`}</>;
    case "project.grant_removed":
      return <>{`removed access from ${granteeText(entry)}.`}</>;
    case "project.visibility_changed":
      return <>{`changed the visibility to ${VISIBILITY_LABELS[entry.to_visibility] ?? "another value"}.`}</>;
    // Packet 165 (DEC-62.12): the owner transfer names both owners. An empty name never shows the ID.
    case "project.owner_changed":
      return <>{`transferred the ownership from ${personText(entry.from_owner)} to ${personText(entry.to_owner)}.`}</>;
    // Packet 166 (DEC-62.12): the archive entries.
    case "project.archived":
      return <>archived the project.</>;
    case "project.restored":
      return <>restored the project.</>;
    default:
      // Packet 158: an action that this page does not know, for example one of a later packet.
      // A neutral text, and no field of the entry is read.
      return <>changed the project.</>;
  }
}
