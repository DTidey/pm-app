// Packet 100 AC3: the person picker (CF-16, CF-08, AC-26 rules 8 and 9, AT-122 picker screen).
// It searches `GET /api/v1/people` with the field and the record, page by page. It offers only the
// people of the answer, so an inactive person is never offered for a new selection.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { useState } from "react";
import { afterEach, expect, test, vi } from "vitest";

import type { ApiResult } from "./api";
import type { PickerRecord } from "./peopleApi";
import { PersonPicker } from "./PersonPicker";
import type { FieldPerson } from "./taskApi";
import { callsTo, deferred, json, stubApi } from "./testSupport";

const FIELD_ID = "0190f000-0000-7000-8000-000000000122";
const TASK_ID = "0190c000-0000-7000-8000-000000000122";
const PEOPLE = `/api/v1/people?field_id=${FIELD_ID}`;

function person(n: number, teams: string[] = ["Platform"]) {
  return { id: `0190d000-0000-7000-8000-0000000001${String(n).padStart(2, "0")}`, name: `Person ${n}`, teams };
}

function field(cardinality: "single" | "multiple") {
  return { field_id: FIELD_ID, key: "f_people", label: "Reviewers", type: "person", settings: { cardinality } };
}

const send = <T,>(call: () => Promise<ApiResult<T>>) => call();

function Harness(props: {
  cardinality?: "single" | "multiple";
  record?: PickerRecord;
  initial?: FieldPerson[];
  stale?: () => boolean;
  onChange?: (chosen: FieldPerson[]) => void;
}) {
  const [chosen, setChosen] = useState<FieldPerson[]>(props.initial ?? []);
  return (
    <PersonPicker
      field={field(props.cardinality ?? "multiple")}
      idBase="picker"
      record={props.record ?? { taskId: TASK_ID }}
      chosen={chosen}
      onChange={(next) => {
        setChosen(next);
        props.onChange?.(next);
      }}
      disabled={false}
      send={send}
      stale={props.stale}
    />
  );
}

function search(text: string) {
  fireEvent.change(screen.getByLabelText("Search people for Reviewers"), { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: "Search" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// AC3 (AT-122, AC-26 rule 9): the request names the field, the task and the text. Each result
// shows the name and the team names only. "More people" asks for the next page with its cursor.
test("AT-122: the picker searches by name, page by page, and adds people", async () => {
  const first = `GET ${PEOPLE}&task_id=${TASK_ID}&q=Per`;
  const second = `GET ${PEOPLE}&task_id=${TASK_ID}&q=Per&cursor=c1`;
  const fetchMock = stubApi({
    [first]: () => json({ items: [person(1), person(2, [])], next_cursor: "c1" }),
    [second]: () => json({ items: [person(3, ["Data", "Platform"])], next_cursor: null }),
  });
  const onChange = vi.fn();
  render(<Harness onChange={onChange} />);
  search(" Per ");
  await screen.findByRole("button", { name: "Choose Person 1 (Platform)" });
  expect(screen.getByRole("button", { name: "Choose Person 2" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "More people" }));
  await screen.findByRole("button", { name: "Choose Person 3 (Data, Platform)" });
  expect(callsTo(fetchMock, first)).toHaveLength(1);
  expect(screen.queryByRole("button", { name: "More people" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Choose Person 1 (Platform)" }));
  fireEvent.click(screen.getByRole("button", { name: "Choose Person 3 (Data, Platform)" }));
  expect(onChange).toHaveBeenLastCalledWith([
    { id: person(1).id, name: "Person 1", active: true },
    { id: person(3).id, name: "Person 3", active: true },
  ]);
  // A chosen person is offered no more.
  expect(screen.queryByRole("button", { name: "Choose Person 1 (Platform)" })).toBeNull();
});

// AC3 (CF-16): a single field holds one person. A new choice replaces the old one.
test("AT-122: a single person field replaces the chosen person", async () => {
  stubApi({ [`GET ${PEOPLE}&task_id=${TASK_ID}`]: () => json({ items: [person(1), person(2)], next_cursor: null }) });
  const onChange = vi.fn();
  render(<Harness cardinality="single" initial={[{ id: "old", name: "Old Person", active: true }]} onChange={onChange} />);
  search("");
  fireEvent.click(await screen.findByRole("button", { name: "Choose Person 2 (Platform)" }));
  expect(onChange).toHaveBeenLastCalledWith([{ id: person(2).id, name: "Person 2", active: true }]);
});

// AC3 (CF-16, AT-122 20-person case): with 20 people chosen, the picker offers no 21st.
test("AT-122: a multiple field offers no 21st person", async () => {
  const twenty = Array.from({ length: 20 }, (_, i) => ({ id: `chosen-${i}`, name: `Chosen ${i}`, active: true }));
  stubApi({ [`GET ${PEOPLE}&task_id=${TASK_ID}`]: () => json({ items: [person(21)], next_cursor: null }) });
  render(<Harness initial={twenty} />);
  expect(screen.getByText(/20 people are chosen/)).toBeTruthy();
  search("");
  const offered = await screen.findByRole("button", { name: "Choose Person 21 (Platform)" });
  expect(offered).toHaveProperty("disabled", true);
});

// AC3 (CF-08, AC-26 rule 6, AT-56 display): a stored inactive person shows as inactive and can be
// removed. The picker offers only the answer of the server, which never holds an inactive person.
test("AT-122: a stored inactive person shows as inactive and is never offered again", async () => {
  const inactive = { id: person(9).id, name: "Person 9", active: false };
  stubApi({ [`GET ${PEOPLE}&task_id=${TASK_ID}&q=Person`]: () => json({ items: [person(1)], next_cursor: null }) });
  const onChange = vi.fn();
  render(<Harness initial={[inactive]} onChange={onChange} />);
  expect(screen.getByText(/Person 9 \(inactive\)/)).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Remove Person 9 (inactive)" }));
  expect(onChange).toHaveBeenLastCalledWith([]);
  search("Person");
  await screen.findByRole("button", { name: "Choose Person 1 (Platform)" });
  expect(screen.queryByText(/Person 9/)).toBeNull();
});

// AC3 (AC-26 rule 8, packets 094 and 102): the record forms of a new project task and of a new
// operational task.
test("AT-122: the picker of a new task names the project, or the operational record", async () => {
  const project = "0190a000-0000-7000-8000-000000000001";
  const fetchMock = stubApi({
    [`GET ${PEOPLE}&record_type=task&project_id=${project}`]: () => json({ items: [], next_cursor: null }),
    [`GET ${PEOPLE}&record_type=task`]: () => json({ items: [], next_cursor: null }),
  });
  const view = render(<Harness record={{ projectId: project }} />);
  search("");
  await screen.findByText("No people match.");
  view.unmount();
  render(<Harness record={{ operational: true }} />);
  search("");
  await screen.findByText("No people match.");
  expect(callsTo(fetchMock, `GET ${PEOPLE}&record_type=task`)).toHaveLength(1);
});

// AC3 (AC-26 rule 8): a refused search gets the missing-record answer. The picker says so and
// offers nobody.
test("a refused search offers nobody", async () => {
  stubApi({ [`GET ${PEOPLE}&task_id=${TASK_ID}`]: () => json({ type: "not_found" }, 404) });
  render(<Harness />);
  search("");
  await screen.findByText("You cannot choose people for this field.");
  expect(screen.queryAllByRole("button", { name: /^Choose / })).toHaveLength(0);
});

// AC7 (spec 065 purge generation): a search answer that arrives after a purge offers nobody.
test("AT-107: a search answer from before a purge offers nobody", async () => {
  const gate = deferred();
  stubApi({
    [`GET ${PEOPLE}&task_id=${TASK_ID}`]: () => gate.promise,
  });
  const state = { purged: false };
  render(<Harness stale={() => state.purged} />);
  search("");
  state.purged = true;
  await act(async () => gate.resolve(json({ items: [person(1)], next_cursor: null })));
  // Round 2: the search ends, and the stale answer offers nobody
  await waitFor(() => expect(screen.queryByText("Searching.")).toBeNull());
  expect(screen.getByRole("button", { name: "Search" })).toHaveProperty("disabled", false);
  expect(screen.queryByRole("button", { name: /^Choose / })).toBeNull();
});
