// Packet 096 (BK-01, DEC-52.5, DEC-52.6, DEC-52.8): the bar of the board select mode. It shows the
// count, Clear selection and the two Increment 3 actions: replace a person (or remove them) and
// change the responsible team. Preview sends the selected IDs only, never a filter (BK-01).
// Packet 161 (BK-01, DEC-52.5): the archive of Done tasks. It has no value to choose. The preview
// names each task that is not Done, and nothing changes.
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import type { ApiResult, Interaction, OnSignedOut } from "./api";
import { type BoardTarget, type Person, listEligiblePeople, listTeamPeople } from "./boardApi";
import type { Selection } from "./boardSelection";
import type { BulkFlow, Runner } from "./BulkDialog";
import { BULK_MAX, type BulkAction } from "./bulkApi";
import { personName } from "./taskApi";
import { type Team, listUsableTeams } from "./teamsApi";

type ActionKind = BulkAction["action"];

export const BULK_PREVIEW_ID = "bulk-preview";

interface Choices {
  teams: Team[] | null;
  people: Person[] | null;
}

interface BarProps {
  target: BoardTarget;
  selection: Selection;
  flow: BulkFlow;
  run: Runner;
  onSignedOut: OnSignedOut;
}

// The teams and the eligible people of the board, read once when the bar opens. A purge drops
// the answers (the runner of the board).
function useChoices(target: BoardTarget, run: Runner, onSignedOut: OnSignedOut): Choices {
  const [choices, setChoices] = useState<Choices>({ teams: null, people: null });
  useEffect(() => {
    let live = true;
    const read = async <T,>(call: () => Promise<ApiResult<T>>, key: keyof Choices) => {
      const result = await run(call);
      if (!live || result === null) {
        return;
      }
      if (result.kind === "signed-out") {
        onSignedOut(result.reason);
      } else if (result.kind === "ok") {
        setChoices((current) => ({ ...current, [key]: result.data }));
      }
    };
    const interaction: Interaction = "background";
    void read(() => listUsableTeams(interaction), "teams");
    void read(
      () =>
        target.kind === "project"
          ? listEligiblePeople(target.id, interaction)
          : listTeamPeople(target.id, interaction),
      "people",
    );
    return () => {
      live = false;
    };
  }, [target, run, onSignedOut]);
  return choices;
}

// The people on the selected cards, once each, in name order.
function assigneesOf(selection: Selection): Person[] {
  const found = new Map<string, Person>();
  for (const card of selection.cards) {
    for (const person of card.assignees) {
      found.set(person.id, person);
    }
  }
  return [...found.values()].sort((a, b) => personName(a).localeCompare(personName(b)));
}

interface ActionState {
  kind: ActionKind;
  setKind: (kind: ActionKind) => void;
  remove: string;
  setRemove: (id: string) => void;
  add: string;
  setAdd: (id: string) => void;
  teamId: string;
  setTeamId: (id: string) => void;
}

// The chosen action and its values. Null while a value is missing, or when the person to remove
// is no longer on a selected card.
function chosenAction(state: ActionState, assignees: Person[]): BulkAction | null {
  if (state.kind === "archive") {
    return { action: "archive" };
  }
  if (state.kind === "change_team") {
    return state.teamId === "" ? null : { action: "change_team", team_id: state.teamId };
  }
  if (state.remove === "" || !assignees.some((person) => person.id === state.remove)) {
    return null;
  }
  const add = state.add === "" ? {} : { add_user_id: state.add };
  return { action: "replace_assignee", remove_user_id: state.remove, ...add };
}

function useActionState(): ActionState {
  const [kind, setKind] = useState<ActionKind>("replace_assignee");
  const [remove, setRemove] = useState("");
  const [add, setAdd] = useState("");
  const [teamId, setTeamId] = useState("");
  return { kind, setKind, remove, setRemove, add, setAdd, teamId, setTeamId };
}

function PersonSelect(props: {
  id: string;
  label: string;
  empty: string;
  value: string;
  people: Person[];
  onChange: (id: string) => void;
}) {
  return (
    <div className="field">
      <label htmlFor={props.id}>{props.label}</label>
      <NativeSelect id={props.id} value={props.value} onChange={(e) => props.onChange(e.target.value)}>
        <option value="">{props.empty}</option>
        {props.people.map((person) => (
          <option key={person.id} value={person.id}>
            {personName(person)}
          </option>
        ))}
      </NativeSelect>
    </div>
  );
}

// The values of the chosen action: the two people of a replacement, or the new team.
function ActionFields({ state, assignees, choices }: { state: ActionState; assignees: Person[]; choices: Choices }) {
  if (state.kind === "archive") {
    return <p className="field">Only Done tasks can be archived.</p>;
  }
  if (state.kind === "change_team") {
    return (
      <div className="field">
        <label htmlFor="bulk-team">New team</label>
        <NativeSelect id="bulk-team" value={state.teamId} onChange={(e) => state.setTeamId(e.target.value)}>
          <option value="">Choose a team</option>
          {(choices.teams ?? []).map((team) => (
            <option key={team.id} value={team.id}>
              {team.name}
            </option>
          ))}
        </NativeSelect>
      </div>
    );
  }
  const others = (choices.people ?? []).filter((person) => person.id !== state.remove);
  return (
    <>
      <PersonSelect id="bulk-remove" label="Person to remove" empty="Choose a person" value={state.remove} people={assignees} onChange={state.setRemove} />
      <PersonSelect id="bulk-add" label="Person to add" empty="No one (remove only)" value={state.add} people={others} onChange={state.setAdd} />
    </>
  );
}

export function BoardSelectionBar({ target, selection, flow, run, onSignedOut }: BarProps) {
  const state = useActionState();
  const choices = useChoices(target, run, onSignedOut);
  const assignees = assigneesOf(selection);
  const count = selection.cards.length;
  const action = chosenAction(state, assignees);
  const preview = () => {
    if (action === null || count === 0) {
      return;
    }
    const cards = selection.cards;
    const ids = cards.map((card) => card.id);
    void flow.preview({ ...action, task_ids: ids }, cards.map((card) => card.display_id));
  };
  return (
    <div className="panel selection-bar" role="region" aria-label="Selection">
      <p role="status">
        {count} selected{selection.full ? `. At most ${BULK_MAX} tasks can be selected.` : ""}
      </p>
      {selection.notice !== "" && <p role="status">{selection.notice}</p>}
      <div className="actions">
        <div className="field">
          <label htmlFor="bulk-action">Action</label>
          <NativeSelect id="bulk-action" value={state.kind} onChange={(e) => state.setKind(e.target.value as ActionKind)}>
            <option value="replace_assignee">Replace assignee</option>
            <option value="change_team">Change team</option>
            <option value="archive">Archive Done tasks</option>
          </NativeSelect>
        </div>
        <ActionFields state={state} assignees={assignees} choices={choices} />
      </div>
      <div className="actions">
        <Button
          id={BULK_PREVIEW_ID}
          type="button"
          disabled={action === null || count === 0 || flow.pending}
          onClick={preview}
        >
          Preview
        </Button>
        <Button variant="outline" type="button" disabled={count === 0} onClick={selection.clear}>
          Clear selection
        </Button>
      </div>
      {flow.message !== "" && <p role="alert">{flow.message}</p>}
    </div>
  );
}
