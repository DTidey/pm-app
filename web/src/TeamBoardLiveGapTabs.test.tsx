// Packet 122 (Increment 3 Gap tests, part C): AT-107.17, the team board part of the client purge.
// A Contributor reads Research pipeline (R) only through the Platform team grant and is a member
// of Data. Two tabs show the Data team board, which holds an R card. Tab one shows the filter
// options of the board. Tab two also shows the task page of another R task with its editor open.
// An administrator removes the Platform membership. The model is AT-107.2 in LiveGapTabs.test.tsx.
// Packet 137 (G1, option A): the test also reads the stored query data of both tabs directly, and
// it reads the whole content of the browser storage and of a Cache Storage fake.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { TeamBoard } from "./Board";
import type { TaskCard } from "./boardApi";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import type { TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { storedStrings } from "./queryDataTestSupport";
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
// Packet 137 round 2: a person whom only R names and who is not on the R card. Only the people
// list of the filter options (useFilterOptions) holds the name.
const IRIS = { id: "0190d000-0000-7000-8000-000000000078", name: "Iris Insider" };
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
const R_VALUES = ["Secret plan", "T-5", "Research pipeline", "P-31", "Rhea Restricted", "Write docs", "First draft", "Secret draft", "T-30", IRIS.name];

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
      () => ({ items: [ADA, RHEA, IRIS], total: 3, next_cursor: null }),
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
  const { container } = render(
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
  return { tabs, fakes, container };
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

// The R values in the stored query data of one tab: every string in the hook states of its tree.
function rStored(container: HTMLElement, tab: HTMLElement, where: string) {
  const stored = storedStrings(container, tab).join("|");
  return R_VALUES.filter((text) => stored.includes(text)).map((text) => `${where} ${tab.dataset.testid}: ${text}`);
}

// The R values in the whole browser storage, read at the end.
function rInStorage() {
  const stored = [window.localStorage, window.sessionStorage].flatMap((storage) =>
    Object.keys(storage).map((key) => `${key}=${storage.getItem(key)}`),
  );
  return R_VALUES.filter((text) => stored.join("|").includes(text));
}

// The R values in every storage write that the spy recorded.
function rWritten(setItem: { mock: { calls: string[][] } }) {
  const writes = setItem.mock.calls.map(([key, value]) => `${key}=${value}`).join("|");
  return R_VALUES.filter((text) => writes.includes(text));
}

// A Cache Storage fake that keeps what the app puts, so the test reads the content of every cache.
// The app opens no cache (it only deletes them at sign-out, api.ts), but a later change can. Each
// cache has the write methods `put`, `add` and `addAll` and the read methods `match` and `keys`.
const ORIGIN = "https://pm.localhost:8443";
const urlOf = (request: RequestInfo | URL) =>
  new URL(request instanceof Request ? request.url : String(request), ORIGIN).href;

function cacheStorage() {
  const stores = new Map<string, Map<string, string>>();
  const open = async (name: string) => {
    const store = stores.get(name) ?? new Map<string, string>();
    stores.set(name, store);
    const put = async (request: RequestInfo | URL, response: Response) => {
      store.set(urlOf(request), await response.clone().text());
    };
    const add = async (request: RequestInfo | URL) => put(request, await fetch(urlOf(request)));
    return {
      put,
      add,
      addAll: async (requests: (RequestInfo | URL)[]) => {
        await Promise.all(requests.map(add));
      },
      match: async (request: RequestInfo | URL) => {
        const body = store.get(urlOf(request));
        return body === undefined ? undefined : new Response(body);
      },
      keys: async () => [...store.keys()].map((url) => new Request(url)),
    };
  };
  const fake = { keys: async () => [...stores.keys()], open, delete: async (name: string) => stores.delete(name) };
  // The read goes through the public methods only: the cache names, then the requests and the
  // answers of each cache.
  const rCached = async () => {
    const content: string[] = [];
    for (const name of await fake.keys()) {
      const cache = await fake.open(name);
      content.push(name);
      for (const request of await cache.keys()) {
        content.push(request.url, (await (await cache.match(request))?.text()) ?? "");
      }
    }
    return R_VALUES.filter((text) => content.join("|").includes(text));
  };
  return { fake, rCached };
}

// The removal, then the control frames of both tabs: tab one and tab two get `view.refetch` for
// the board, and tab two gets `subscription.closed` for the task page.
function lose(r: ReturnType<typeof server>, fakes: FakeServer[]) {
  r.remove();
  const [first, second] = fakes.map((fake) => fake.last);
  first.frame({ type: "view.refetch", sub: first.subOf(TOPIC) });
  second.frame({ type: "view.refetch", sub: second.subOf(TOPIC) });
  second.frame({ type: "subscription.closed", sub: second.subOf(TASK_TOPIC), reason: "access" });
}

// The stored query data of the tabs are the team board answers, the filter options (the people
// and the project lists) and the task page answer. Tab two also holds the draft of its editor.
// The app writes only the column choice to the browser storage, with IDs only (DEC-29.5). So the
// test records every storage write of the whole run, from before the loss, and reads the storage
// and the caches at the end. Each read has a control that shows it finds an R value.
test("AT-107.17: a direct read finds no R card or value in the views, the stored query data or the browser storage and caches of either tab", async () => {
  const setItem = vi.spyOn(Storage.prototype, "setItem");
  const caches = cacheStorage();
  vi.stubGlobal("caches", caches.fake);
  const probe = await caches.fake.open("probe");
  await probe.put("/probe", new Response(R_CARD.title));
  // `addAll` fetches each request. The probe answer comes from a stub, before the API stub of the run.
  vi.stubGlobal("fetch", vi.fn(async () => new Response("probe")));
  await probe.addAll([`/probe/${RESEARCH.display_id}`]);
  window.sessionStorage.setItem("probe", RESEARCH.name);
  // The control of the cache read: a body that `put` wrote and a request URL that `addAll` wrote
  expect(await caches.rCached()).toEqual([R_CARD.title, RESEARCH.display_id]);
  expect(rInStorage()).toEqual([RESEARCH.name]); // the control of the storage read
  // The control of the write spy: it sees the jsdom write of the probe, and the write read finds it
  expect(setItem).toHaveBeenCalledWith("probe", RESEARCH.name);
  expect(rWritten(setItem)).toEqual([RESEARCH.name]);
  await caches.fake.delete("probe");
  window.sessionStorage.removeItem("probe");
  setItem.mockClear();
  const r = server();
  const { tabs, fakes, container } = await twoTabs(r);
  expect(rLeft("before").length).toBe(R_VALUES.length); // the control: every R value showed
  // The control of the state read: tab one holds the R card and the filter options, tab two
  // also holds the task page and the draft of its editor. Only the filter options of tab one hold
  // IRIS, so the read must reach the useFilterOptions hook as well as the board hooks.
  const boardValues = ["Secret plan", "T-5", "Research pipeline", "P-31", "Rhea Restricted"];
  const tabOne = [...boardValues, IRIS.name];
  const tabTwo = R_VALUES.filter((text) => text !== IRIS.name);
  expect(rStored(container, tabs[0], "before")).toEqual(tabOne.map((text) => `before tab-1: ${text}`));
  expect(rStored(container, tabs[1], "before")).toEqual(tabTwo.map((text) => `before tab-2: ${text}`));
  lose(r, fakes);
  const stored = (where: string) => tabs.flatMap((tab) => rStored(container, tab, where));
  expect(rLeft("at once")).toEqual([]);
  // The stored query data at once: the expected-fail test at the end of the file.
  await r.release();
  await wait(400);
  await r.release();
  // The Data team board stays readable, so both tabs show what the reload returns
  for (const tab of tabs) {
    await within(tab).findByText("Kept card");
  }
  await within(tabs[1]).findByText("This task was not found.");
  expect(rLeft("after the reloads")).toEqual([]);
  expect(stored("after the reloads")).toEqual([]);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await wait(100);
  await r.release();
  await wait(100);
  expect(rLeft("after a focus")).toEqual([]);
  expect(stored("after a focus")).toEqual([]);
  expect(rWritten(setItem)).toEqual([]);
  expect(rInStorage()).toEqual([]);
  expect(await caches.rCached()).toEqual([]);
});

// Packet 137, expected to fail (AT-107.17, AC-29 rule 9): after the purge, the team board of each
// tab keeps the last R board answer in the `seenResult` ref of `useBoardFieldUpkeep`
// (boardFieldUpkeep.ts) until the reload answers. The purge sets the `result` state to null, and
// the ref keeps its old answer. The views show no R value. The case outcome holds after the
// reload (the test above, which also runs the controls of this setup). This "at once" check is
// stricter than AC-29 rule 2 (refetch, then remove). The main AT-107.17 test above guards the
// shared setup: it runs the same server and tabs with every control, so a broken setup fails that
// test, not only this one. David Tidey confirmed on 2026-12-27 that a later packet clears the ref
// on the purge. That packet turns this test into a normal assertion.
test.fails("AT-107.17 (expected to fail: the board keeps the R answer in a ref until the reload answers): the stored query data of both tabs hold no R value at once", async () => {
  const r = server();
  const { tabs, fakes, container } = await twoTabs(r);
  lose(r, fakes);
  expect(tabs.flatMap((tab) => rStored(container, tab, "at once"))).toEqual([]);
});
