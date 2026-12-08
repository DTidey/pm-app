// Packet 037: the search results page (FND-01). The server decides every result, its order and
// the total (AC-21). A Portfolio viewer gets projects only (AC-02). A task links to its page, a
// project to its board. The heading takes focus after each new search, so keyboard users start
// at the results.
import { useEffect, useRef } from "react";

import type { ApiResult } from "./api";
import { WORKFLOW_LABELS } from "./labels";
import { Link } from "./Link";
import { type Navigate, projectPath, taskPath } from "./route";
import type { SearchPage, SearchProject, SearchResult, SearchTask } from "./searchApi";
import { useSearch } from "./useSearch";

interface SearchProps {
  // Null when no search ran in this page memory, for example after a reload of /search.
  term: string | null;
  readsTasks: boolean;
  navigate: Navigate;
  onSignedOut: () => void;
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
  const data = useSearch(term, onSignedOut);
  return (
    <>
      <p>Results for: {term}</p>
      <ResultList
        result={data.result}
        empty={readsTasks ? "No projects or tasks match." : "No projects match."}
        loadingMore={data.loadingMore}
        onMore={() => void data.loadMore()}
        onRetry={() => void data.reload("user")}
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
  navigate: Navigate;
}

function ResultList({ result, empty, loadingMore, onMore, onRetry, navigate }: ResultListProps) {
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
        <button type="button" onClick={onRetry}>
          Try again
        </button>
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
      <ul className="search-results">
        {items.map((item) => (
          <ResultRow key={`${item.type}:${item.id}`} item={item} navigate={navigate} />
        ))}
      </ul>
      {next !== null && (
        <button type="button" className="load-more" disabled={loadingMore} onClick={onMore}>
          Load more
        </button>
      )}
    </>
  );
}

function ResultRow({ item, navigate }: { item: SearchResult; navigate: Navigate }) {
  return item.type === "project" ? (
    <ProjectRow project={item} navigate={navigate} />
  ) : (
    <TaskRow task={item} navigate={navigate} />
  );
}

function ProjectRow({ project, navigate }: { project: SearchProject; navigate: Navigate }) {
  return (
    <li className="card">
      <p className="card-id">{project.display_id}</p>
      <p className="card-title">
        <Link to={projectPath(project.id)} navigate={navigate}>
          {project.name}
        </Link>
      </p>
      <p>Project board</p>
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
      <p>Task. Status: {WORKFLOW_LABELS[task.status]}</p>
      <p>{task.project === null ? "Operational" : `Project: ${task.project.name} (${task.project.display_id})`}</p>
      <p className="card-team">Team: {task.team.name}</p>
    </li>
  );
}
