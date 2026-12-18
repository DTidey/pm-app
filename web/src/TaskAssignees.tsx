// Packet 019: the assignees of the task page (TK-03, KX-07). A writer removes an assignee or adds
// an eligible person. The server decides eligibility (TK-03.P, AC-17).
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import type { ApiResult } from "./api";
import type { Person } from "./boardApi";
import {
  type TaskDetail,
  addAssignee,
  getCandidates,
  personName,
  removeAssignee,
} from "./taskApi";
import type { Guarded } from "./useTaskPage";

const FAILURES: Partial<Record<ApiResult<unknown>["kind"], string>> = {
  forbidden: "You cannot change the assignees of this task.",
  "invalid-reference": "This person cannot be assigned.",
  "not-found": "This task is no longer available.",
};

interface TaskAssigneesProps {
  task: TaskDetail;
  writer: boolean;
  busy: boolean;
  csrfToken: () => string;
  request: Guarded;
  write: Guarded;
  report: (notice: string, alert: string) => void;
}

export function TaskAssignees(props: TaskAssigneesProps) {
  const { task, writer, busy, csrfToken, request, write, report } = props;
  const [candidates, setCandidates] = useState<Person[] | null>(null);
  // Packet 043 round 3: the task load that the shown list belongs to. Add waits for a list of the
  // current load, so it never combines an older eligibility list with a newer task.
  const [listLoad, setListLoad] = useState<TaskDetail | null>(null);
  const [chosen, setChosen] = useState("");
  const loads = useRef(0);
  const shownScope = useRef("");
  // Review round 1: eligibility depends on the responsible team and the project. A list of
  // another scope goes at once, and an older answer changes nothing. Packet 043 (round 2):
  // eligibility also depends on grants and memberships, which the task fields do not show, so
  // the list reloads after every load of the task, also a focus reload.
  const scope = `${task.team.id}:${task.project?.id ?? ""}`;

  useEffect(() => {
    const load = ++loads.current;
    if (shownScope.current !== scope) {
      shownScope.current = scope;
      setCandidates(null);
      setChosen("");
    }
    if (!writer) {
      return;
    }
    void getCandidates(task.id, "background", request).then((result) => {
      if (result === null || load !== loads.current) {
        return; // the page closed, or a newer list is loading
      }
      // A denied or failed list shows no add control. The server still checks every add.
      setCandidates(result.kind === "ok" ? result.data : null);
      setListLoad(task);
    });
  }, [writer, request, task, scope]);
  const current = listLoad === task;

  const assigned = new Set(task.assignees.map((person) => person.id));
  const free = (candidates ?? []).filter((person) => !assigned.has(person.id));
  const selected = free.some((person) => person.id === chosen) ? chosen : "";

  const change = async (person: Person, add: boolean) => {
    const call = add
      ? () => addAssignee(task.id, person.id, csrfToken())
      : () => removeAssignee(task.id, person.id, csrfToken());
    report("", "");
    const result = await write(call);
    if (result === null || result.kind === "signed-out") {
      return;
    }
    if (result.kind === "ok") {
      report(`${personName(person)} ${add ? "added" : "removed"}.`, "");
      setChosen("");
      return;
    }
    report("", FAILURES[result.kind] ?? "The change failed.");
  };

  return (
    <section aria-labelledby="assignees-heading">
      <h3 id="assignees-heading">Assignees</h3>
      {task.assignees.length === 0 ? (
        <p>Unassigned</p>
      ) : (
        <ul>
          {task.assignees.map((person) => (
            <li key={person.id}>
              {personName(person)}{" "}
              {writer && (
                <Button
                  variant="outline"
                  type="button"
                  disabled={busy}
                  aria-label={`Remove ${personName(person)}`}
                  onClick={() => void change(person, false)}
                >
                  Remove
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      {writer && candidates !== null && (
        <div className="actions">
          <label htmlFor="add-assignee">Add assignee</label>
          <NativeSelect id="add-assignee" value={selected} disabled={busy} onChange={(event) => setChosen(event.target.value)}>
            <option value="">Choose a person</option>
            {free.map((person) => (
              <option key={person.id} value={person.id}>
                {personName(person)}
              </option>
            ))}
          </NativeSelect>
          <Button
            variant="outline"
            type="button"
            disabled={busy || selected === "" || !current}
            onClick={() => {
              const person = free.find((item) => item.id === selected);
              if (person !== undefined && current) {
                void change(person, true);
              }
            }}
          >
            Add
          </Button>
        </div>
      )}
    </section>
  );
}
