// Packet 122 (Increment 3 Gap tests, part C): AT-107.17, the team board part of the client purge.
// A Contributor reads Research pipeline (R) only through the Platform team grant and is a member
// of Data. Two tabs show the Data team board, which holds an R card. Tab one shows the filter
// options of the board. Tab two also shows the task page of another R task with its editor open.
// An administrator removes the Platform membership. The model is AT-107.2 in LiveGapTabs.test.tsx.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { TeamBoard } from "./Board";
import type { TaskCard } from "./boardApi";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import type { TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { CONTRIBUTOR, DATA, board, callsTo, card, deferred, json, stubApi } from "./testSupport";

const BASE = `/api/v1/teams/${DATA.id}/board`;
const BOARD = `GET ${BASE}?done=recent`;
const PEOPLE = `GET ${BASE}/people?limit=200`;
const PROJECTS = `GET ${BASE}/projects`;
const TOPIC = `team-board:${DATA.id}`;
const TASK_ID = "0190c000-0000-7000-8000-000000000030";
const TASK_TOPIC = `task:${TASK_ID}`;
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const NOT_FOUND = () => json({ type: "not_found", title: "Not found.", status: 404 }, 404);

// R and its values: the project, the R card, the task page and a person whom only R names.
const RESEARCH = { id: "0190a000-0000-7000-8000-000000000031", display_id: "P-31", name: "Research pipeline" };
const OPEN = { id: "0190a000-0000-7000-8000-000000000032", display_id: "P-32", name: "Open roadmap" };
const ADA = { id: "0190d000-0000-7000-8000-000000000001", name: "Ada Lovelace" };
const RHEA = { id: "0190d000-0000-7000-8000-000000000077", name: "Rhea Restricted" };
const R_CARD: TaskCard = { ...card(5, "todo"), team: DATA, title: "Secret plan", project: RESEARCH, assignees: [RHEA] };
const KEPT: TaskCard = { ...card(6, "todo"), team: DATA, title: "Kept card", project: OPEN };
const R_TASK: Task = {
  id: TASK_ID,
  display_id: "T-30",
  title: "Write docs",
  description: "First draft",
  status: "todo",
  archived: false,
  project: RESEARCH,
  team: DATA,
  assignees: [RHEA],
  detail_revision: 1,
  workflow_revision: 1,
  scope_revision: 1,
  change_revision: 3,
  updated_by: RHEA,
};
const R_VALUES = ["Secret plan", "T-5", "Research pipeline", "P-31", "Rhea Restricted", "Write docs", "First draft", "Secret draft", "T-30"];

let clients: LiveClient[] = [];

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  clients.forEach((client) => client.dispose());
  clients = [];
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

const wait = (ms: number) => act(async () => new Promise((resolve) => setTimeout(resolve, ms)));

// Before the removal every read answers with R. After it, each read waits until `release()`, so
// the checks "at once" run before any reload answers. The released reads answer without R: the
// Data team board keeps the other card, and the task page of R answers 404.
function server() {
  let removed = false;
  const held: (() => void)[] = [];
  const read = (before: () => unknown, after: () => Response) => () => {
    if (!removed) {
      return json(before());
    }
    const answer = deferred();
    held.push(() => answer.resolve(after()));
    return answer.promise;
  };
  const fetchMock = stubApi({
    [BOARD]: read(() => board([R_CARD, KEPT]), () => json(board([KEPT]))),
    [PEOPLE]: read(
      () => ({ items: [ADA, RHEA], total: 2, next_cursor: null }),
      () => json({ items: [ADA], total: 1, next_cursor: null }),
    ),
    [PROJECTS]: read(() => ({ items: [OPEN, RESEARCH] }), () => json({ items: [OPEN] })),
    [TASK]: read(() => R_TASK, NOT_FOUND),
    [ACTIVITY]: read(() => ({ items: [], total: 0, next_cursor: null }), NOT_FOUND),
    [`GET /api/v1/teams?limit=200`]: () => json({ items: [{ ...DATA, retired: false }], total: 1, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json({ items: [RHEA], total: 1, next_cursor: null }),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () =>
      json({ team: DATA, detach: false, destinations: [], total: 0 }),
  });
  const release = async () => {
    while (held.length > 0) {
      await act(async () => held.splice(0).forEach((answer) => answer()));
    }
  };
  return { fetchMock, remove: () => (removed = true), release };
}

function tabClient(fake: FakeServer) {
  const client = new LiveClient({
    csrfToken: CONTRIBUTOR.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: fake.factory,
    random: () => 0,
    onSessionEnded: vi.fn(),
    onCheckSession: vi.fn(),
  });
  clients.push(client);
  client.start();
  return client;
}

async function twoTabs(r: ReturnType<typeof server>) {
  const fakes = [new FakeServer(), new FakeServer()];
  const [one, two] = fakes.map(tabClient);
  const teamBoard = <TeamBoard teamId={DATA.id} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />;
  render(
    <>
      <div data-testid="tab-1">
        <LiveContext.Provider value={one}>{teamBoard}</LiveContext.Provider>
      </div>
      <div data-testid="tab-2">
        <LiveContext.Provider value={two}>
          {teamBoard}
          <TaskDetail taskId={TASK_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />
        </LiveContext.Provider>
      </div>
    </>,
  );
  const tabs = [screen.getByTestId("tab-1"), screen.getByTestId("tab-2")];
  await within(tabs[0]).findByText("Secret plan");
  await within(tabs[1]).findByRole("heading", { level: 2, name: "Write docs (T-30)" });
  fakes.forEach((fake) => fake.accept());
  await waitFor(() => expect(callsTo(r.fetchMock, BOARD)).toHaveLength(4));
  for (const tab of tabs) {
    await within(tab).findByText("Live");
  }
  fireEvent.click(within(tabs[0]).getByRole("button", { name: "Show filters" }));
  await within(tabs[0]).findByRole("checkbox", { name: "Research pipeline (P-31)" });
  fireEvent.change(await within(tabs[0]).findByLabelText("Assigned to"), { target: { value: "people" } });
  await within(tabs[0]).findByText(RHEA.name);
  fireEvent.click(within(tabs[1]).getByRole("button", { name: "Edit" }));
  const form = within(tabs[1]).getByRole("form", { name: "Edit task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Secret draft" } });
  return { tabs, fakes };
}

function rLeft(where: string) {
  const page = document.body.textContent ?? "";
  const values = [...document.querySelectorAll("input, textarea, select")].map(
    (control) => (control as HTMLInputElement).value,
  );
  return R_VALUES.filter((text) => page.includes(text) || values.join("|").includes(text)).map(
    (text) => `${where}: ${text}`,
  );
}

// The stored query data of the tabs are the team board answers, the filter options (the people
// and the project lists) and the task page answer. The app writes only the column choice to the
// browser storage, with IDs only (DEC-29.5), and opens no Cache Storage cache. So the test records
// every storage write and every cache opening of the whole run, from before the loss.
test("AT-107.17: no R card or value stays in the views, the stored query data or the browser caches of either tab", async () => {
  const setItem = vi.spyOn(Storage.prototype, "setItem");
  const openCache = vi.fn();
  vi.stubGlobal("caches", { keys: async () => [], open: openCache, delete: vi.fn() });
  const r = server();
  const { tabs, fakes } = await twoTabs(r);
  expect(rLeft("before").length).toBe(R_VALUES.length); // the control: every R value showed
  r.remove();
  const [first, second] = fakes.map((fake) => fake.last);
  first.frame({ type: "view.refetch", sub: first.subOf(TOPIC) });
  second.frame({ type: "view.refetch", sub: second.subOf(TOPIC) });
  second.frame({ type: "subscription.closed", sub: second.subOf(TASK_TOPIC), reason: "access" });
  expect(rLeft("at once")).toEqual([]);
  await r.release();
  await wait(400);
  await r.release();
  // The Data team board stays readable, so both tabs show what the reload returns
  for (const tab of tabs) {
    await within(tab).findByText("Kept card");
  }
  await within(tabs[1]).findByText("This task was not found.");
  expect(rLeft("after the reloads")).toEqual([]);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await wait(100);
  await r.release();
  await wait(100);
  expect(rLeft("after a focus")).toEqual([]);
  const writes = setItem.mock.calls.map(([key, stored]) => `${key}=${stored}`).join("|");
  expect(R_VALUES.filter((text) => writes.includes(text))).toEqual([]);
  expect(openCache).not.toHaveBeenCalled();
});
