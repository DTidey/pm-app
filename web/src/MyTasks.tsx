// Packet 024: the fixed My tasks page (MY-01), the landing page of Contributors and
// administrators. It lists the tasks where the user is a stored assignee and that the user can
// still read. Filters: state (Done only when checked), work origin, responsible team and project.
// The address keeps the filters. The server decides every row, count and option (AC-21).
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import type { ApiResult } from "./api";
import { ArchiveLabels } from "./ArchiveLabels";
import { cleanIds } from "./boardFilters";
import { WORKFLOW_LABELS, WORKFLOW_STATES, type WorkflowState } from "./labels";
import { Link } from "./Link";
import { StatusBadge } from "./StatusBadge";
import {
  DEFAULT_MY_FILTERS,
  type MyTask,
  type MyTaskFilters,
  type MyTaskOptions,
  type MyTaskPage,
  ORIGIN_LABELS,
  type WorkOrigin,
  myFilterQuery,
  parseMyFilters,
} from "./myTasksApi";
import { IncludeArchived } from "./IncludeArchived";
import { type Navigate, replaceQuery, taskPath } from "./route";
import { useMyTasks } from "./useMyTasks";
import type { OnSignedOut } from "./api";

interface MyTasksProps {
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

function toggled<T>(values: T[], value: T, on: boolean): T[] {
  return on ? [...values, value] : values.filter((item) => item !== value);
}

export function MyTasks({ navigate, onSignedOut }: MyTasksProps) {
  const [filters, setFilters] = useState<MyTaskFilters>(() => parseMyFilters(window.location.search));
  const data = useMyTasks(filters, onSignedOut);
  const filtered = myFilterQuery(filters) !== "";
  const change = (next: MyTaskFilters) => {
    replaceQuery(myFilterQuery(next));
    setFilters(next);
  };
  const prune = usePruneAfterSwitch(filters, data.options, change);
  return (
    <section aria-labelledby="my-tasks-heading">
      <h2 id="my-tasks-heading">My tasks</h2>
      <p>Tasks assigned to you that you can access.</p>
      <div className="actions">
        <Button variant="outline" type="button" onClick={() => void data.reload("user")}>
          Refresh
        </Button>
        {filtered && (
          <Button variant="outline" type="button" onClick={() => change(DEFAULT_MY_FILTERS)}>
            Clear filters
          </Button>
        )}
      </div>
      <IncludeArchived
        checked={filters.includeArchived === true}
        onChange={(checked) => {
          prune.current = !checked;
          change({ ...filters, includeArchived: checked });
        }}
      />
      <MyTaskFilterControls filters={filters} options={data.options} onChange={change} />
      <MyTaskList
        result={data.result}
        filtered={filtered}
        loadingMore={data.loadingMore || data.reloading}
        onMore={() => void data.loadMore()}
        navigate={navigate}
      />
    </section>
  );
}

// Packet 167 round 2 (D-06): under Unarchived only, no archived project is a choice. After the
// switch goes off, the first options answer drops each team or project filter that it no longer
// offers, so no hidden filter empties the list. Other filter ids stay as before.
function usePruneAfterSwitch(
  filters: MyTaskFilters,
  options: ApiResult<MyTaskOptions> | null,
  change: (next: MyTaskFilters) => void,
) {
  const prune = useRef(false);
  const latest = useRef({ filters, change });
  useEffect(() => {
    latest.current = { filters, change };
  });
  useEffect(() => {
    if (!prune.current || options?.kind !== "ok") {
      return;
    }
    prune.current = false;
    const current = latest.current.filters;
    const teams = new Set(options.data.teams.map((team) => team.id));
    const projects = new Set(options.data.projects.map((project) => project.id));
    const next = {
      ...current,
      teams: current.teams.filter((id) => teams.has(id)),
      projects: current.projects.filter((id) => projects.has(id)),
    };
    if (next.teams.length !== current.teams.length || next.projects.length !== current.projects.length) {
      latest.current.change(next);
    }
  }, [options]);
  return prune;
}

interface FilterControlsProps {
  filters: MyTaskFilters;
  options: ApiResult<MyTaskOptions> | null;
  onChange: (filters: MyTaskFilters) => void;
}

function MyTaskFilterControls({ filters, options, onChange }: FilterControlsProps) {
  const choices = options?.kind === "ok" ? options.data : null;
  const changeState = (state: WorkflowState, on: boolean) => {
    const states = toggled(filters.states, state, on);
    onChange({ ...filters, states: WORKFLOW_STATES.filter((s) => states.includes(s)) });
  };
  return (
    <div className="filter-controls">
      <fieldset className="filter-choices">
        <legend>State</legend>
        {WORKFLOW_STATES.map((state) => {
          const checked = filters.states.includes(state);
          return (
            <label key={state}>
              <input
                type="checkbox"
                checked={checked}
                // At least one state stays checked.
                disabled={checked && filters.states.length === 1}
                onChange={(event) => changeState(state, event.target.checked)}
              />{" "}
              {WORKFLOW_LABELS[state]}
            </label>
          );
        })}
      </fieldset>
      <label>
        Work origin{" "}
        <NativeSelect
          value={filters.origin ?? ""}
          onChange={(event) =>
            onChange({ ...filters, origin: (event.target.value || null) as WorkOrigin | null })
          }
        >
          <option value="">Any</option>
          <option value="project">{ORIGIN_LABELS.project}</option>
          <option value="operational">{ORIGIN_LABELS.operational}</option>
        </NativeSelect>
      </label>
      <IdChoices
        legend="Responsible team"
        items={choices?.teams}
        chosen={filters.teams}
        onChange={(teams) => onChange({ ...filters, teams })}
      />
      <IdChoices
        legend="Project"
        items={choices?.projects.map((p) => ({ id: p.id, name: `${p.name} (${p.display_id})` }))}
        chosen={filters.projects}
        onChange={(projects) => onChange({ ...filters, projects })}
      />
      {options !== null && options.kind !== "ok" && options.kind !== "signed-out" && (
        <p role="alert">The filter options could not be loaded.</p>
      )}
    </div>
  );
}

interface IdChoicesProps {
  legend: string;
  items: { id: string; name: string }[] | undefined;
  chosen: string[];
  onChange: (ids: string[]) => void;
}

function IdChoices({ legend, items, chosen, onChange }: IdChoicesProps) {
  return (
    <fieldset className="filter-choices">
      <legend>{legend}</legend>
      {items?.length === 0 && <p>None.</p>}
      {items?.map((item) => (
        <label key={item.id}>
          <input
            type="checkbox"
            checked={chosen.includes(item.id)}
            onChange={(event) => onChange(cleanIds(toggled(chosen, item.id, event.target.checked)))}
          />{" "}
          {item.name}
        </label>
      ))}
    </fieldset>
  );
}

interface MyTaskListProps {
  result: ApiResult<MyTaskPage> | null;
  filtered: boolean;
  loadingMore: boolean;
  onMore: () => void;
  navigate: Navigate;
}

const FAILURES: Partial<Record<ApiResult<MyTaskPage>["kind"], string>> = {
  forbidden: "My tasks is not available for your role.",
  "invalid-reference": "A filter is not available. Clear filters to see your tasks.",
};

function MyTaskList({ result, filtered, loadingMore, onMore, navigate }: MyTaskListProps) {
  if (result === null) {
    return <p>Loading.</p>;
  }
  if (result.kind === "signed-out") {
    return null;
  }
  if (result.kind !== "ok") {
    return <p role="alert">{FAILURES[result.kind] ?? "Your tasks could not be loaded. Try Refresh."}</p>;
  }
  const { items, total, next_cursor: next } = result.data;
  if (items.length === 0) {
    return <p>{filtered ? "No tasks match the filters." : "No tasks are assigned to you."}</p>;
  }
  return (
    <>
      <p>
        {items.length} of {total} shown
      </p>
      <ul className="my-tasks" role="list">
        {items.map((task) => (
          <MyTaskRow key={task.id} task={task} navigate={navigate} />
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

// MY-01: each task once, with a direct link to its page.
function MyTaskRow({ task, navigate }: { task: MyTask; navigate: Navigate }) {
  return (
    <li className="card">
      <p className="card-id">{task.display_id}</p>
      <p className="card-title">
        <Link to={taskPath(task.id)} navigate={navigate}>
          {task.title}
        </Link>
      </p>
      <p>
        <StatusBadge status={task.status}>Status: {WORKFLOW_LABELS[task.status]}</StatusBadge>
        <ArchiveLabels labels={task.archive_labels} />
      </p>
      <p>{task.project === null ? "Operational" : `Project: ${task.project.name} (${task.project.display_id})`}</p>
      <p className="card-team">Team: {task.team.name}</p>
    </li>
  );
}
