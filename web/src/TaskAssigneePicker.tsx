// Packet 045: the assignees of a new task (KX-06, TK-03). The list holds the eligible people that
// the server returned. The server checks every chosen person again when it saves the task.
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import type { Person } from "./boardApi";
import { FieldError, describedBy } from "./FieldError";
import { personName } from "./taskApi";

interface TaskAssigneePickerProps {
  // The eligible people, or null while they load or after a failed load.
  people: Person[] | null;
  failed: boolean;
  chosen: Person[];
  disabled: boolean;
  errors: string[] | undefined;
  onChange: (chosen: Person[]) => void;
}

export function TaskAssigneePicker(props: TaskAssigneePickerProps) {
  const { people, failed, chosen, disabled, errors, onChange } = props;
  const [selected, setSelected] = useState("");
  const taken = new Set(chosen.map((person) => person.id));
  const free = (people ?? []).filter((person) => !taken.has(person.id));
  const current = free.some((person) => person.id === selected) ? selected : "";

  const add = () => {
    const person = free.find((item) => item.id === current);
    if (person !== undefined) {
      onChange([...chosen, person]);
      setSelected("");
    }
  };

  return (
    <fieldset className="field">
      <legend>Assignees (optional)</legend>
      {chosen.length === 0 ? (
        <p>No assignees</p>
      ) : (
        <ul>
          {chosen.map((person) => (
            <li key={person.id}>
              {personName(person)}{" "}
              <Button
                variant="outline"
                type="button"
                disabled={disabled}
                aria-label={`Remove ${personName(person)}`}
                onClick={() => onChange(chosen.filter((item) => item.id !== person.id))}
              >
                Remove
              </Button>
            </li>
          ))}
        </ul>
      )}
      {people !== null && (
        <div className="actions">
          <label htmlFor="task-assignee">Add assignee</label>
          <NativeSelect
            id="task-assignee"
            value={current}
            disabled={disabled}
            onChange={(event) => setSelected(event.target.value)}
            {...describedBy("task-assignees-error", errors)}
          >
            <option value="">Choose a person</option>
            {free.map((person) => (
              <option key={person.id} value={person.id}>
                {personName(person)}
              </option>
            ))}
          </NativeSelect>
          <Button variant="outline" type="button" disabled={disabled || current === ""} onClick={add}>
            Add
          </Button>
        </div>
      )}
      {failed && <p role="alert">The people list failed to load. You can create the task without assignees.</p>}
      <FieldError id="task-assignees-error" messages={errors} />
    </fieldset>
  );
}
