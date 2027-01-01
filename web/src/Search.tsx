// Packet 037: the search results page (FND-01). The server decides every result, its order and
// the total (AC-21). A Portfolio viewer gets projects only (AC-02). A task links to its page, a
// project to its board. A viewer gets no board (AC-02), so a viewer's project names are text, as
// in ProjectList. The heading takes focus after each new search, so keyboard users start
// at the results.
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import type { ApiResult } from "./api";
import { ArchiveLabels } from "./ArchiveLabels";
import { INCLUDE_ARCHIVED_QUERY, IncludeArchived, includesArchived } from "./IncludeArchived";
import { WORKFLOW_LABELS } from "./labels";
import { Link } from "./Link";
import { type Navigate, projectPath, replaceQuery, taskPath } from "./route";
import type { SearchPage, SearchProject, SearchResult, SearchTask } from "./searchApi";
import { useSearch } from "./useSearch";
import type { OnSignedOut } from "./api";

interface SearchProps {
  // Null when no search ran in this page memory, for example after a reload of /search.
  term: string | null;
  readsTasks: boolean;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

export function Search({ term, readsTasks, navigate, onSignedOut }: SearchProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (term !== null) {
      heading.current?.focus();
    }
  }, [term]);
  return (
    <section aria-labelledby="search-heading">
      <h2 id="search-heading" ref={heading} tabIndex={-1}>
        Search results
      </h2>
      {term === null ? (
        <p>{prompt(readsTasks)}</p>
      ) : (
        <Results term={term} readsTasks={readsTasks} navigate={navigate} onSignedOut={onSignedOut} />
      )}
    </section>
  );
}

function prompt(readsTasks: boolean): string {
  return readsTasks
    ? "Enter a project name, a task title or a display ID such as T-1042 in the search box."
    : "Enter a project name or a display ID such as P-12 in the search box.";
}

function Results({ term, readsTasks, navigate, onSignedOut }: SearchProps & { term: string }) {
  // Packet 167 (FND-01, DEC-62.5, AC-29 rule 10): the switch value is in the address, the term
  // never is.
  const [includeArchived, setIncludeArchived] = useState(() => includesArchived(window.location.search));
  const data = useSearch(term, onSignedOut, includeArchived);
  const change = (checked: boolean) => {
    replaceQuery(checked ? INCLUDE_ARCHIVED_QUERY : "");
    setIncludeArchived(checked);
  };
  return (
    <>
      {/* Round 3: the term can be 200 characters with no space, so it wraps (styles/index.css). */}
      <p className="search-term">Results for: {term}</p>
      <IncludeArchived checked={includeArchived} onChange={change} />
      <ResultList
        result={data.result}
        empty={readsTasks ? "No projects or tasks match." : "No projects match."}
        loadingMore={data.loadingMore}
        onMore={() => void data.loadMore()}
        onRetry={() => void data.reload("user")}
        boards={readsTasks}
        navigate={navigate}
      />
    </>
  );
}

interface ResultListProps {
  result: ApiResult<SearchPage> | null;
  empty: string;
  loadingMore: boolean;
  onMore: () => void;
  onRetry: () => void;
  // False for a Portfolio viewer: no board link (AC-02).
  boards: boolean;
  navigate: Navigate;
}

function ResultList(props: ResultListProps) {
  const { result, empty, loadingMore, onMore, onRetry, boards, navigate } = props;
  if (result === null) {
    return <p role="status">Searching.</p>;
  }
  if (result.kind === "signed-out") {
    return null;
  }
  if (result.kind === "invalid") {
    return <p role="alert">The search term is not valid. Use 1 to 200 characters.</p>;
  }
  if (result.kind !== "ok") {
    return (
      <div className="actions">
        <p role="alert">The search failed.</p>
        <Button variant="outline" type="button" onClick={onRetry}>
          Try again
        </Button>
      </div>
    );
  }
  const { items, total, next_cursor: next } = result.data;
  if (items.length === 0) {
    return <p>{empty}</p>;
  }
  return (
    <>
      <p>
        {items.length} of {total} shown
      </p>
      <ul className="search-results" role="list">
        {items.map((item) => (
          <ResultRow key={`${item.type}:${item.id}`} item={item} boards={boards} navigate={navigate} />
        ))}
      </ul>
      {next !== null && (
        <Button variant="outline" type="button" className="load-more" disabled={loadingMore} onClick={onMore}>
          Load more
        </Button>
      )}
    </>
  );
}

interface RowProps {
  item: SearchResult;
  boards: boolean;
  navigate: Navigate;
}

function ResultRow({ item, boards, navigate }: RowProps) {
  return item.type === "project" ? (
    <ProjectRow project={item} boards={boards} navigate={navigate} />
  ) : (
    <TaskRow task={item} navigate={navigate} />
  );
}

interface ProjectRowProps {
  project: SearchProject;
  boards: boolean;
  navigate: Navigate;
}

function ProjectRow({ project, boards, navigate }: ProjectRowProps) {
  return (
    <li className="card">
      <p className="card-id">{project.display_id}</p>
      <p className="card-title">
        {boards ? (
          <Link to={projectPath(project.id)} navigate={navigate}>
            {project.name}
          </Link>
        ) : (
          project.name
        )}
      </p>
      <p>
        {boards ? "Project board" : "Project"}
        {project.archived === true && <ArchiveLabels labels={["project_archived"]} />}
      </p>
    </li>
  );
}

function TaskRow({ task, navigate }: { task: SearchTask; navigate: Navigate }) {
  return (
    <li className="card">
      <p className="card-id">{task.display_id}</p>
      <p className="card-title">
        <Link to={taskPath(task.id)} navigate={navigate}>
          {task.title}
        </Link>
      </p>
      <p>
        Task. Status: {WORKFLOW_LABELS[task.status]}
        <ArchiveLabels labels={task.archive_labels} />
      </p>
      <p>{task.project === null ? "Operational" : `Project: ${task.project.name} (${task.project.display_id})`}</p>
      <p className="card-team">Team: {task.team.name}</p>
    </li>
  );
}
