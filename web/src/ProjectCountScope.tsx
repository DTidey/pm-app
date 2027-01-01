// Packet 167 (I4-13, D-06, DEC-62.7): the task counts of the project page with a scope choice.
// Unarchived only is the default and uses the counts of the page answer. So an archived project
// shows zero by default. Another scope reads the project again with `archive_scope`. A new page
// answer (a live `counts` change or a save) reads that scope again, so the counts stay current.
// Every reader of the project sees its counts, viewers included (D-03.C).
import { useEffect, useId, useState } from "react";

import { NativeSelect } from "@/components/ui/native-select";

import type { OnSignedOut } from "./api";
import { ARCHIVE_SCOPES, ARCHIVE_SCOPE_LABELS, type ArchiveScope, getProjectInScope, isArchiveScope } from "./archiveViewsApi";
import { WORKFLOW_LABELS, WORKFLOW_STATES } from "./labels";
import type { ProjectDetail, TaskCounts } from "./projectsApi";
import { TableScroll } from "./TableScroll";

type Shown = { scope: ArchiveScope; counts: TaskCounts } | { scope: ArchiveScope; problem: true };

export function ProjectCountScope({ project, onSignedOut }: { project: ProjectDetail; onSignedOut: OnSignedOut }) {
  const selectId = useId();
  const [scope, setScope] = useState<ArchiveScope>("unarchived_only");
  const [shown, setShown] = useState<Shown | null>(null);
  useEffect(() => {
    if (scope === "unarchived_only") {
      return undefined;
    }
    let current = true;
    void getProjectInScope(project.id, scope, "background").then((answer) => {
      if (!current) {
        return;
      }
      if (answer.kind === "signed-out") {
        onSignedOut(answer.reason);
      } else if (answer.kind === "ok") {
        setShown({ scope, counts: answer.data.task_counts });
      } else {
        setShown({ scope, problem: true });
      }
    });
    return () => {
      current = false;
    };
  }, [project, scope, onSignedOut]);
  const scoped = scope === "unarchived_only" ? { scope, counts: project.task_counts } : shown?.scope === scope ? shown : null;
  return (
    <>
      <h3 id="project-counts-heading">Task counts</h3>
      <div className="flex items-center gap-2">
        <label htmlFor={selectId} className="text-sm">
          Archive scope
        </label>
        <NativeSelect
          id={selectId}
          value={scope}
          onChange={(event) => {
            if (isArchiveScope(event.target.value)) {
              setScope(event.target.value);
            }
          }}
        >
          {ARCHIVE_SCOPES.map((value) => (
            <option key={value} value={value}>
              {ARCHIVE_SCOPE_LABELS[value]}
            </option>
          ))}
        </NativeSelect>
      </div>
      {scoped === null && <p role="status">Loading.</p>}
      {scoped !== null && "problem" in scoped && <p role="alert">The counts did not load. Try Refresh.</p>}
      {scoped !== null && "counts" in scoped && <CountTable counts={scoped.counts} />}
    </>
  );
}

function CountTable({ counts }: { counts: TaskCounts }) {
  return (
    <TableScroll label="Task counts table">
      <table aria-labelledby="project-counts-heading">
        <thead>
          <tr>
            {WORKFLOW_STATES.map((state) => (
              <th scope="col" key={state}>
                {WORKFLOW_LABELS[state]}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            {WORKFLOW_STATES.map((state) => (
              <td key={state} className="tabular-nums">
                {counts[state]}
              </td>
            ))}
          </tr>
        </tbody>
      </table>
    </TableScroll>
  );
}
